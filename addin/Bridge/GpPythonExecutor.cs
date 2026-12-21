using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;
using ArcGIS.Desktop.Core.Geoprocessing;
using ArcGIS.Desktop.Framework.Threading.Tasks;
using ArcGIS.Desktop.Mapping;

namespace ArcGISProMCP.Bridge
{
    internal sealed class GpPythonExecutor
    {
        private static readonly JsonSerializerOptions JsonOptions = new()
        {
            PropertyNameCaseInsensitive = true,
            WriteIndented = false,
        };

        public async Task<BridgeExecuteResponse> ExecuteAsync(
            BridgeExecuteRequest request,
            CancellationToken cancellationToken)
        {
            string requestId = string.IsNullOrWhiteSpace(request.RequestId)
                ? Guid.NewGuid().ToString("N")
                : request.RequestId;

            string tempRoot = Path.Combine(Path.GetTempPath(), "ArcGISProMCP", requestId);
            string requestJsonPath = Path.Combine(tempRoot, "request.json");
            string responseJsonPath = Path.Combine(tempRoot, "response.json");

            try
            {
                Directory.CreateDirectory(tempRoot);

                string requestJson = JsonSerializer.Serialize(request, JsonOptions);
                await File.WriteAllTextAsync(
                    requestJsonPath,
                    requestJson,
                    new UTF8Encoding(encoderShouldEmitUTF8Identifier: false),
                    cancellationToken).ConfigureAwait(false);

                string toolboxToolPath = ResolveBundledToolboxToolPath();
                var parameters = Geoprocessing.MakeValueArray(requestJsonPath, responseJsonPath);

                var progressorSource = new CancelableProgressorSource(
                    $"MCP Live Bridge: {request.ToolName}",
                    "Cancelling MCP command...");

                using CancellationTokenRegistration cancelReg = cancellationToken.Register(() =>
                {
                    try
                    {
                        progressorSource.CancellationTokenSource.Cancel();
                    }
                    catch
                    {
                    }
                });

                // Execute GP Python Script Tool directly outside QueuedTask.Run with GPExecuteToolFlags.None
                IGPResult gpResult = await Geoprocessing.ExecuteToolAsync(
                    toolboxToolPath,
                    parameters,
                    environments: null,
                    progressor: progressorSource.Progressor,
                    flags: GPExecuteToolFlags.None).ConfigureAwait(false);

                List<string> gpMessages = gpResult.Messages?
                    .Select(m => m.Text ?? string.Empty)
                    .Where(t => !string.IsNullOrWhiteSpace(t))
                    .ToList() ?? new List<string>();

                // Refresh active MapView / TOC on MCT after successful GP execution
                if (!gpResult.IsFailed && !gpResult.IsCanceled)
                {
                    try
                    {
                        await QueuedTask.Run(() =>
                        {
                            MapView.Active?.Redraw(false);
                        }).ConfigureAwait(false);
                    }
                    catch
                    {
                        // Best-effort view refresh.
                    }
                }

                if (File.Exists(responseJsonPath))
                {
                    string rawResponse = await File.ReadAllTextAsync(responseJsonPath, Encoding.UTF8, CancellationToken.None).ConfigureAwait(false);
                    BridgeExecuteResponse? parsed = JsonSerializer.Deserialize<BridgeExecuteResponse>(rawResponse, JsonOptions);
                    if (parsed != null)
                    {
                        parsed.Undoable = false;
                        if (parsed.GeoprocessingMessages == null || parsed.GeoprocessingMessages.Count == 0)
                        {
                            parsed.GeoprocessingMessages = gpMessages;
                        }
                        return parsed;
                    }
                }

                if (gpResult.IsCanceled || cancellationToken.IsCancellationRequested)
                {
                    return new BridgeExecuteResponse
                    {
                        Success = false,
                        ErrorCode = "CANCELLED",
                        Message = $"Geoprocessing tool for '{request.ToolName}' was cancelled.",
                        Undoable = false,
                        GeoprocessingMessages = gpMessages,
                    };
                }

                string errorDetail = gpMessages.Count > 0
                    ? string.Join(Environment.NewLine, gpMessages)
                    : $"Bundled GP Python tool failed for '{request.ToolName}' without writing response.json.";

                return new BridgeExecuteResponse
                {
                    Success = false,
                    ErrorCode = "EXECUTION_ERROR",
                    Message = errorDetail,
                    Undoable = false,
                    GeoprocessingMessages = gpMessages,
                };
            }
            finally
            {
                try
                {
                    if (Directory.Exists(tempRoot))
                    {
                        Directory.Delete(tempRoot, recursive: true);
                    }
                }
                catch
                {
                    // Best-effort cleanup so lingering handles never mask the tool result.
                }
            }
        }

        private static string ResolveBundledToolboxToolPath()
        {
            string assemblyDir = Path.GetDirectoryName(typeof(GpPythonExecutor).Assembly.Location)
                ?? AppContext.BaseDirectory;
            string pytPath = Path.Combine(assemblyDir, "Toolbox", "ArcGISProMCPBridge.pyt");
            return $"{pytPath}\\ExecuteBridgeCommand";
        }
    }
}
