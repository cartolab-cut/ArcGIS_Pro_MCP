using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading;
using System.Threading.Tasks;

namespace ArcGISProMCP.Bridge
{
    internal sealed class BridgeHttpServer
    {
        private const int MaxHeaderBytes = 16 * 1024;
        private const int MaxBodyBytes = 4 * 1024 * 1024; // 4 MB
        private const int SocketIoTimeoutMs = 15_000;

        private readonly BridgeCommandCoordinator _coordinator;
        private readonly object _syncLock = new();

        private TcpListener? _listener;
        private CancellationTokenSource? _serverCts;
        private byte[]? _tokenUtf8;

        public int? Port { get; private set; }
        public string? Token { get; private set; }

        public BridgeHttpServer(BridgeCommandCoordinator coordinator)
        {
            _coordinator = coordinator;
        }

        public int Start(string bearerToken)
        {
            lock (_syncLock)
            {
                StopInternal();

                var listener = new TcpListener(IPAddress.Loopback, 0);
                listener.Start();

                int boundPort = ((IPEndPoint)listener.LocalEndpoint).Port;
                _listener = listener;
                _serverCts = new CancellationTokenSource();
                Token = bearerToken;
                _tokenUtf8 = Encoding.UTF8.GetBytes(bearerToken);
                Port = boundPort;

                CancellationToken ct = _serverCts.Token;
                _ = Task.Run(() => AcceptLoopAsync(listener, ct), CancellationToken.None);

                return boundPort;
            }
        }

        public void Stop()
        {
            lock (_syncLock)
            {
                StopInternal();
            }
        }

        private void StopInternal()
        {
            try
            {
                _serverCts?.Cancel();
            }
            catch
            {
            }

            try
            {
                _listener?.Stop();
            }
            catch
            {
            }

            _serverCts?.Dispose();
            _serverCts = null;
            _listener = null;
            Port = null;
            Token = null;
            _tokenUtf8 = null;
        }

        private async Task AcceptLoopAsync(TcpListener listener, CancellationToken ct)
        {
            while (!ct.IsCancellationRequested)
            {
                TcpClient client;
                try
                {
                    client = await listener.AcceptTcpClientAsync(ct).ConfigureAwait(false);
                }
                catch (OperationCanceledException)
                {
                    break;
                }
                catch (ObjectDisposedException)
                {
                    break;
                }
                catch (SocketException)
                {
                    if (ct.IsCancellationRequested)
                    {
                        break;
                    }
                    continue;
                }

                _ = Task.Run(() => HandleClientAsync(client, ct), CancellationToken.None);
            }
        }

        private async Task HandleClientAsync(TcpClient client, CancellationToken ct)
        {
            using (client)
            {
                try
                {
                    client.ReceiveTimeout = SocketIoTimeoutMs;
                    client.SendTimeout = SocketIoTimeoutMs;

                    using NetworkStream stream = client.GetStream();
                    HttpParsedRequest? request = await ReadHttpRequestAsync(stream, ct).ConfigureAwait(false);
                    if (request == null)
                    {
                        await WriteJsonResponseAsync(
                            stream,
                            400,
                            "Bad Request",
                            new { success = false, error_code = "BAD_REQUEST", message = "Malformed HTTP request." },
                            ct).ConfigureAwait(false);
                        return;
                    }

                    if (request.PayloadTooLarge)
                    {
                        await WriteJsonResponseAsync(
                            stream,
                            413,
                            "Payload Too Large",
                            new { success = false, error_code = "PAYLOAD_TOO_LARGE", message = $"Request body exceeds {MaxBodyBytes} bytes." },
                            ct).ConfigureAwait(false);
                        return;
                    }

                    // Validate Host header against 127.0.0.1:<port>
                    int? expectedPort = Port;
                    if (!expectedPort.HasValue ||
                        !request.Headers.TryGetValue("host", out string? hostHeader) ||
                        !string.Equals(hostHeader.Trim(), $"127.0.0.1:{expectedPort.Value}", StringComparison.OrdinalIgnoreCase))
                    {
                        await WriteJsonResponseAsync(
                            stream,
                            403,
                            "Forbidden",
                            new { success = false, error_code = "INVALID_HOST", message = "Invalid Host header." },
                            ct).ConfigureAwait(false);
                        return;
                    }

                    // Validate Authorization: Bearer <token> in constant time
                    if (!ValidateBearerToken(request.Headers))
                    {
                        await WriteJsonResponseAsync(
                            stream,
                            401,
                            "Unauthorized",
                            new { success = false, error_code = "UNAUTHORIZED", message = "Invalid or missing bearer token." },
                            ct).ConfigureAwait(false);
                        return;
                    }

                    if (string.Equals(request.Method, "GET", StringComparison.OrdinalIgnoreCase) &&
                        string.Equals(request.Path, "/health", StringComparison.Ordinal))
                    {
                        var health = new
                        {
                            status = "ok",
                            pid = Environment.ProcessId,
                            state = _coordinator.IsPaused ? "paused" : "connected",
                            project_path = _coordinator.ActiveProjectPath,
                            execute_arcpy_enabled = _coordinator.ExecuteArcPyEnabled,
                        };
                        await WriteJsonResponseAsync(stream, 200, "OK", health, ct).ConfigureAwait(false);
                        return;
                    }

                    if (string.Equals(request.Method, "POST", StringComparison.OrdinalIgnoreCase) &&
                        string.Equals(request.Path, "/execute", StringComparison.Ordinal))
                    {
                        BridgeExecuteRequest? execReq;
                        try
                        {
                            execReq = JsonSerializer.Deserialize<BridgeExecuteRequest>(request.BodyBytes);
                        }
                        catch (JsonException ex)
                        {
                            await WriteJsonResponseAsync(
                                stream,
                                400,
                                "Bad Request",
                                new { success = false, error_code = "BAD_REQUEST", message = $"Invalid JSON payload: {ex.Message}" },
                                ct).ConfigureAwait(false);
                            return;
                        }

                        if (execReq == null)
                        {
                            await WriteJsonResponseAsync(
                                stream,
                                400,
                                "Bad Request",
                                new { success = false, error_code = "BAD_REQUEST", message = "Empty JSON payload." },
                                ct).ConfigureAwait(false);
                            return;
                        }

                        BridgeHttpResult result = await _coordinator.ExecuteAsync(execReq).ConfigureAwait(false);
                        await WriteJsonResponseAsync(
                            stream,
                            result.StatusCode,
                            GetReasonPhrase(result.StatusCode),
                            result.Response,
                            ct).ConfigureAwait(false);
                        return;
                    }

                    await WriteJsonResponseAsync(
                        stream,
                        404,
                        "Not Found",
                        new { success = false, error_code = "NOT_FOUND", message = $"Unknown route: {request.Method} {request.Path}" },
                        ct).ConfigureAwait(false);
                }
                catch
                {
                    // Connection aborted or timed out.
                }
            }
        }

        private bool ValidateBearerToken(Dictionary<string, string> headers)
        {
            byte[]? expected = _tokenUtf8;
            if (expected == null || expected.Length == 0)
            {
                return false;
            }

            if (!headers.TryGetValue("authorization", out string? authHeader) || string.IsNullOrEmpty(authHeader))
            {
                return false;
            }

            const string prefix = "Bearer ";
            if (!authHeader.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
            {
                return false;
            }

            string provided = authHeader.Substring(prefix.Length).Trim();
            byte[] providedBytes = Encoding.UTF8.GetBytes(provided);

            if (providedBytes.Length != expected.Length)
            {
                return false;
            }

            return CryptographicOperations.FixedTimeEquals(providedBytes, expected);
        }

        private static async Task<HttpParsedRequest?> ReadHttpRequestAsync(NetworkStream stream, CancellationToken ct)
        {
            using var headerBuffer = new MemoryStream();
            int headerEndIndex = -1;
            byte[]? trailingBodyStart = null;

            byte[] readChunk = new byte[4096];
            while (headerBuffer.Length < MaxHeaderBytes)
            {
                int read = await stream.ReadAsync(readChunk.AsMemory(0, readChunk.Length), ct).ConfigureAwait(false);
                if (read <= 0)
                {
                    return null;
                }

                headerBuffer.Write(readChunk, 0, read);
                byte[] current = headerBuffer.GetBuffer();
                int len = (int)headerBuffer.Length;
                headerEndIndex = FindHeaderTerminator(current, len);
                if (headerEndIndex >= 0)
                {
                    int bodyStartOffset = headerEndIndex + 4;
                    int trailingLen = len - bodyStartOffset;
                    if (trailingLen > 0)
                    {
                        trailingBodyStart = new byte[trailingLen];
                        Buffer.BlockCopy(current, bodyStartOffset, trailingBodyStart, 0, trailingLen);
                    }
                    break;
                }
            }

            if (headerEndIndex < 0)
            {
                return null;
            }

            string headerText = Encoding.ASCII.GetString(headerBuffer.GetBuffer(), 0, headerEndIndex);
            string[] lines = headerText.Split(new[] { "\r\n" }, StringSplitOptions.None);
            if (lines.Length == 0)
            {
                return null;
            }

            string[] requestLineParts = lines[0].Split(' ');
            if (requestLineParts.Length < 2)
            {
                return null;
            }

            string method = requestLineParts[0].Trim();
            string rawTarget = requestLineParts[1].Trim();
            int queryIdx = rawTarget.IndexOf('?');
            string path = queryIdx >= 0 ? rawTarget.Substring(0, queryIdx) : rawTarget;

            var headers = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            for (int i = 1; i < lines.Length; i++)
            {
                int colon = lines[i].IndexOf(':');
                if (colon > 0)
                {
                    string name = lines[i].Substring(0, colon).Trim().ToLowerInvariant();
                    string value = lines[i].Substring(colon + 1).Trim();
                    headers[name] = value;
                }
            }

            int contentLength = 0;
            if (headers.TryGetValue("content-length", out string? clStr))
            {
                if (!int.TryParse(clStr, out contentLength) || contentLength < 0)
                {
                    return null;
                }
            }

            if (contentLength > MaxBodyBytes)
            {
                return new HttpParsedRequest
                {
                    Method = method,
                    Path = path,
                    Headers = headers,
                    PayloadTooLarge = true,
                };
            }

            byte[] bodyBytes = Array.Empty<byte>();
            if (contentLength > 0)
            {
                bodyBytes = new byte[contentLength];
                int copied = 0;
                if (trailingBodyStart != null)
                {
                    int toCopy = Math.Min(trailingBodyStart.Length, contentLength);
                    Buffer.BlockCopy(trailingBodyStart, 0, bodyBytes, 0, toCopy);
                    copied = toCopy;
                }

                while (copied < contentLength)
                {
                    int read = await stream.ReadAsync(bodyBytes.AsMemory(copied, contentLength - copied), ct).ConfigureAwait(false);
                    if (read <= 0)
                    {
                        return null;
                    }
                    copied += read;
                }
            }

            return new HttpParsedRequest
            {
                Method = method,
                Path = path,
                Headers = headers,
                BodyBytes = bodyBytes,
                PayloadTooLarge = false,
            };
        }

        private static int FindHeaderTerminator(byte[] buffer, int length)
        {
            for (int i = 0; i <= length - 4; i++)
            {
                if (buffer[i] == '\r' && buffer[i + 1] == '\n' && buffer[i + 2] == '\r' && buffer[i + 3] == '\n')
                {
                    return i;
                }
            }
            return -1;
        }

        private static async Task WriteJsonResponseAsync(
            NetworkStream stream,
            int statusCode,
            string reasonPhrase,
            object payload,
            CancellationToken ct)
        {
            byte[] body = JsonSerializer.SerializeToUtf8Bytes(payload);
            string header =
                $"HTTP/1.1 {statusCode} {reasonPhrase}\r\n" +
                $"Content-Type: application/json; charset=utf-8\r\n" +
                $"Content-Length: {body.Length}\r\n" +
                $"Connection: close\r\n\r\n";
            byte[] headerBytes = Encoding.ASCII.GetBytes(header);

            await stream.WriteAsync(headerBytes, ct).ConfigureAwait(false);
            await stream.WriteAsync(body, ct).ConfigureAwait(false);
            await stream.FlushAsync(ct).ConfigureAwait(false);
        }

        private static string GetReasonPhrase(int statusCode) => statusCode switch
        {
            200 => "OK",
            400 => "Bad Request",
            401 => "Unauthorized",
            403 => "Forbidden",
            404 => "Not Found",
            409 => "Conflict",
            413 => "Payload Too Large",
            423 => "Locked",
            429 => "Too Many Requests",
            499 => "Client Closed Request",
            500 => "Internal Server Error",
            504 => "Gateway Timeout",
            _ => "Error",
        };

        private sealed class HttpParsedRequest
        {
            public string Method { get; set; } = string.Empty;
            public string Path { get; set; } = string.Empty;
            public Dictionary<string, string> Headers { get; set; } = new(StringComparer.OrdinalIgnoreCase);
            public byte[] BodyBytes { get; set; } = Array.Empty<byte>();
            public bool PayloadTooLarge { get; set; }
        }
    }
}
