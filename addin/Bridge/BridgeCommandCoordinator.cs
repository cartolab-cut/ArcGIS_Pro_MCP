using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Threading;
using System.Threading.Tasks;

namespace ArcGISProMCP.Bridge
{
    internal sealed class BridgeExecuteRequest
    {
        [JsonPropertyName("request_id")]
        public string RequestId { get; set; } = Guid.NewGuid().ToString("N");

        [JsonPropertyName("command_type")]
        public string CommandType { get; set; } = "gp_python";

        [JsonPropertyName("tool_name")]
        public string ToolName { get; set; } = string.Empty;

        [JsonPropertyName("module")]
        public string Module { get; set; } = string.Empty;

        [JsonPropertyName("args")]
        public JsonElement? Args { get; set; }

        [JsonPropertyName("project_path")]
        public string? ProjectPath { get; set; }

        [JsonPropertyName("timeout_sec")]
        public int TimeoutSec { get; set; } = 60;

        [JsonPropertyName("repo_root")]
        public string RepoRoot { get; set; } = string.Empty;
    }

    internal sealed class BridgeExecuteResponse
    {
        [JsonPropertyName("success")]
        public bool Success { get; set; }

        [JsonPropertyName("result")]
        public object? Result { get; set; }

        [JsonPropertyName("error_code")]
        public string? ErrorCode { get; set; }

        [JsonPropertyName("message")]
        public string? Message { get; set; }

        [JsonPropertyName("undoable")]
        public bool Undoable { get; set; }

        [JsonPropertyName("duration_ms")]
        public long DurationMs { get; set; }

        [JsonPropertyName("stdout")]
        public string Stdout { get; set; } = string.Empty;

        [JsonPropertyName("stderr")]
        public string Stderr { get; set; } = string.Empty;

        [JsonPropertyName("geoprocessing_messages")]
        public List<string> GeoprocessingMessages { get; set; } = new();

        [JsonPropertyName("variables")]
        public object? Variables { get; set; }

        [JsonPropertyName("execution_error")]
        public object? ExecutionError { get; set; }
    }

    internal sealed class BridgeHttpResult
    {
        public int StatusCode { get; init; }
        public BridgeExecuteResponse Response { get; init; } = new();
    }

    internal sealed class BridgeCommandLogEntry
    {
        public string Timestamp { get; init; } = DateTime.Now.ToString("HH:mm:ss");
        public string RequestId { get; init; } = string.Empty;
        public string ToolName { get; init; } = string.Empty;
        public string Status { get; init; } = string.Empty;
        public long DurationMs { get; init; }
        public bool Undoable { get; init; }
        public string Details { get; init; } = string.Empty;
    }

    internal sealed class BridgeCommandCoordinator
    {
        private static readonly TimeSpan GateAcquireTimeout = TimeSpan.FromSeconds(5);

        private readonly NativeProExecutor _nativeExecutor;
        private readonly GpPythonExecutor _gpPythonExecutor;
        private readonly SemaphoreSlim _executionGate = new(1, 1);
        private readonly object _stateLock = new();

        private bool _isPaused;
        private bool _executeArcPyEnabled;
        private string? _activeProjectPath;
        private CancellationTokenSource? _activeUserCancelCts;

        public event Action<BridgeCommandLogEntry>? CommandLogged;
        public event Action<bool>? BusyStateChanged;

        public BridgeCommandCoordinator(
            NativeProExecutor nativeExecutor,
            GpPythonExecutor gpPythonExecutor)
        {
            _nativeExecutor = nativeExecutor;
            _gpPythonExecutor = gpPythonExecutor;
        }

        public bool IsPaused
        {
            get { lock (_stateLock) return _isPaused; }
        }

        public bool ExecuteArcPyEnabled
        {
            get { lock (_stateLock) return _executeArcPyEnabled; }
            set { lock (_stateLock) _executeArcPyEnabled = value; }
        }

        public string? ActiveProjectPath
        {
            get { lock (_stateLock) return _activeProjectPath; }
        }

        public void SetPaused(bool paused)
        {
            lock (_stateLock)
            {
                _isPaused = paused;
            }
        }

        public void SetActiveProjectPath(string? projectPath)
        {
            lock (_stateLock)
            {
                _activeProjectPath = string.IsNullOrWhiteSpace(projectPath) ? null : projectPath;
            }
        }

        public void CancelCurrentCommand()
        {
            CancellationTokenSource? cts;
            lock (_stateLock)
            {
                cts = _activeUserCancelCts;
            }

            try
            {
                cts?.Cancel();
            }
            catch (ObjectDisposedException)
            {
            }
        }

        public async Task<BridgeHttpResult> ExecuteAsync(BridgeExecuteRequest request)
        {
            if (string.IsNullOrWhiteSpace(request.RequestId))
            {
                request.RequestId = Guid.NewGuid().ToString("N");
            }

            if (IsPaused)
            {
                EmitLog(request, "Paused", 0, false, "Rejected while bridge is paused.");
                return new BridgeHttpResult
                {
                    StatusCode = 423,
                    Response = new BridgeExecuteResponse
                    {
                        Success = false,
                        ErrorCode = "BRIDGE_PAUSED",
                        Message = "ArcGIS Pro MCP Live Bridge is currently paused by the user.",
                        Undoable = false,
                    },
                };
            }

            if (string.Equals(request.ToolName, "execute_arcpy_code", StringComparison.OrdinalIgnoreCase) &&
                !ExecuteArcPyEnabled)
            {
                EmitLog(request, "Blocked", 0, false, "In-process execute_arcpy_code is disabled in Dockpane.");
                return new BridgeHttpResult
                {
                    StatusCode = 403,
                    Response = new BridgeExecuteResponse
                    {
                        Success = false,
                        ErrorCode = "EXECUTION_ERROR",
                        Message = "In-process execute_arcpy_code is disabled in the ArcGIS Pro Live Bridge Dockpane.",
                        Undoable = false,
                    },
                };
            }

            if (!IsProjectPathMatch(request.ProjectPath, ActiveProjectPath))
            {
                string msg = $"Target project '{request.ProjectPath}' does not match active ArcGIS Pro project '{ActiveProjectPath ?? "<none>"}'.";
                EmitLog(request, "Mismatch", 0, false, msg);
                return new BridgeHttpResult
                {
                    StatusCode = 409,
                    Response = new BridgeExecuteResponse
                    {
                        Success = false,
                        ErrorCode = "PROJECT_MISMATCH",
                        Message = msg,
                        Undoable = false,
                    },
                };
            }

            bool acquired = await _executionGate.WaitAsync(GateAcquireTimeout).ConfigureAwait(false);
            if (!acquired)
            {
                EmitLog(request, "Busy", 0, false, "Another command is currently running or draining.");
                return new BridgeHttpResult
                {
                    StatusCode = 429,
                    Response = new BridgeExecuteResponse
                    {
                        Success = false,
                        ErrorCode = "BRIDGE_BUSY",
                        Message = "ArcGIS Pro MCP Live Bridge is busy executing another command.",
                        Undoable = false,
                    },
                };
            }

            var sw = Stopwatch.StartNew();
            int timeoutSec = request.TimeoutSec > 0 ? request.TimeoutSec : 60;
            var timeoutCts = new CancellationTokenSource(TimeSpan.FromSeconds(timeoutSec));
            var userCancelCts = new CancellationTokenSource();
            var linkedCts = CancellationTokenSource.CreateLinkedTokenSource(timeoutCts.Token, userCancelCts.Token);

            lock (_stateLock)
            {
                _activeUserCancelCts = userCancelCts;
            }

            BusyStateChanged?.Invoke(true);
            EmitLog(request, "Running", 0, false, $"Executing {request.CommandType} command...");

            Task<BridgeExecuteResponse> executionTask;
            try
            {
                executionTask = string.Equals(request.CommandType, "native", StringComparison.OrdinalIgnoreCase)
                    ? _nativeExecutor.ExecuteAsync(request, linkedCts.Token)
                    : _gpPythonExecutor.ExecuteAsync(request, linkedCts.Token);
            }
            catch (Exception ex)
            {
                sw.Stop();
                ReleaseGateResources(userCancelCts, timeoutCts, linkedCts);
                EmitLog(request, "Error", sw.ElapsedMilliseconds, false, ex.Message);
                return new BridgeHttpResult
                {
                    StatusCode = 500,
                    Response = new BridgeExecuteResponse
                    {
                        Success = false,
                        ErrorCode = "EXECUTION_ERROR",
                        Message = ex.Message,
                        Undoable = false,
                        DurationMs = sw.ElapsedMilliseconds,
                    },
                };
            }

            // Guarantee the execution gate is released ONLY after executionTask finishes draining.
            _ = executionTask.ContinueWith(
                _ => ReleaseGateResources(userCancelCts, timeoutCts, linkedCts),
                CancellationToken.None,
                TaskContinuationOptions.ExecuteSynchronously,
                TaskScheduler.Default);

            try
            {
                BridgeExecuteResponse response = await executionTask.WaitAsync(linkedCts.Token).ConfigureAwait(false);
                sw.Stop();
                response.DurationMs = sw.ElapsedMilliseconds;
                response.Undoable = false;

                if (response.Success)
                {
                    EmitLog(request, "Success", sw.ElapsedMilliseconds, response.Undoable, "Completed.");
                    return new BridgeHttpResult { StatusCode = 200, Response = response };
                }

                if (string.IsNullOrEmpty(response.ErrorCode))
                {
                    response.ErrorCode = "EXECUTION_ERROR";
                }

                int status = response.ErrorCode switch
                {
                    "CANCELLED" => 499,
                    "TIMEOUT" => 504,
                    "BRIDGE_PAUSED" => 423,
                    "BRIDGE_BUSY" => 429,
                    "PROJECT_MISMATCH" => 409,
                    _ => 500,
                };

                EmitLog(request, response.ErrorCode, sw.ElapsedMilliseconds, response.Undoable, response.Message ?? "Failed.");
                return new BridgeHttpResult { StatusCode = status, Response = response };
            }
            catch (OperationCanceledException)
            {
                sw.Stop();
                bool isUserCancel = userCancelCts.IsCancellationRequested;
                string code = isUserCancel ? "CANCELLED" : "TIMEOUT";
                int status = isUserCancel ? 499 : 504;
                string message = isUserCancel
                    ? $"Command '{request.ToolName}' was cancelled by the user in ArcGIS Pro."
                    : $"Command '{request.ToolName}' exceeded timeout of {timeoutSec}s.";

                EmitLog(request, code, sw.ElapsedMilliseconds, false, message);
                return new BridgeHttpResult
                {
                    StatusCode = status,
                    Response = new BridgeExecuteResponse
                    {
                        Success = false,
                        ErrorCode = code,
                        Message = message,
                        Undoable = false,
                        DurationMs = sw.ElapsedMilliseconds,
                    },
                };
            }
            catch (Exception ex)
            {
                sw.Stop();
                EmitLog(request, "Error", sw.ElapsedMilliseconds, false, ex.Message);
                return new BridgeHttpResult
                {
                    StatusCode = 500,
                    Response = new BridgeExecuteResponse
                    {
                        Success = false,
                        ErrorCode = "EXECUTION_ERROR",
                        Message = ex.Message,
                        Undoable = false,
                        DurationMs = sw.ElapsedMilliseconds,
                    },
                };
            }
        }

        private void ReleaseGateResources(
            CancellationTokenSource userCancelCts,
            CancellationTokenSource timeoutCts,
            CancellationTokenSource linkedCts)
        {
            lock (_stateLock)
            {
                if (ReferenceEquals(_activeUserCancelCts, userCancelCts))
                {
                    _activeUserCancelCts = null;
                }
            }

            try { linkedCts.Dispose(); } catch { }
            try { timeoutCts.Dispose(); } catch { }
            try { userCancelCts.Dispose(); } catch { }

            try
            {
                _executionGate.Release();
            }
            catch
            {
            }

            BusyStateChanged?.Invoke(false);
        }

        private void EmitLog(
            BridgeExecuteRequest request,
            string status,
            long durationMs,
            bool undoable,
            string details)
        {
            CommandLogged?.Invoke(new BridgeCommandLogEntry
            {
                Timestamp = DateTime.Now.ToString("HH:mm:ss"),
                RequestId = request.RequestId,
                ToolName = string.IsNullOrWhiteSpace(request.ToolName) ? request.CommandType : request.ToolName,
                Status = status,
                DurationMs = durationMs,
                Undoable = undoable,
                Details = details,
            });
        }

        private static bool IsProjectPathMatch(string? requestedPath, string? activePath)
        {
            if (string.IsNullOrWhiteSpace(requestedPath))
            {
                return true;
            }

            if (string.IsNullOrWhiteSpace(activePath))
            {
                return false;
            }

            try
            {
                string normRequested = Path.GetFullPath(requestedPath).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
                string normActive = Path.GetFullPath(activePath).TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar);
                return string.Equals(normRequested, normActive, StringComparison.OrdinalIgnoreCase);
            }
            catch
            {
                return string.Equals(requestedPath.Trim(), activePath.Trim(), StringComparison.OrdinalIgnoreCase);
            }
        }
    }
}
