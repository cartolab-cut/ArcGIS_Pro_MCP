using System;
using System.ComponentModel;
using System.Threading.Tasks;
using ArcGIS.Desktop.Core;
using ArcGIS.Desktop.Core.Events;
using ArcGIS.Desktop.Framework;
using ArcGIS.Desktop.Framework.Contracts;
using ArcGIS.Desktop.Framework.Events;
using ArcGISProMCP.Bridge;

namespace ArcGISProMCP
{
    internal sealed class ArcGISProMCPModule : Module
    {
        private static ArcGISProMCPModule? _this;

        public static ArcGISProMCPModule Current =>
            _this ??= (ArcGISProMCPModule)FrameworkApplication.FindModule("ArcGISProMCP_Module");

        public BridgeCommandCoordinator Coordinator { get; }
        public BridgeHttpServer HttpServer { get; }

        private bool _isConnected;
        private string? _activeProjectPath;
        private readonly object _lifecycleLock = new();

        public event Action? StateChanged;

        public ArcGISProMCPModule()
        {
            Coordinator = new BridgeCommandCoordinator(
                new NativeProExecutor(),
                new GpPythonExecutor());
            HttpServer = new BridgeHttpServer(Coordinator);
            _activeProjectPath = GetCurrentProjectPath();
            Coordinator.SetActiveProjectPath(_activeProjectPath);
        }

        public bool IsConnected
        {
            get
            {
                lock (_lifecycleLock)
                {
                    return _isConnected;
                }
            }
        }

        public bool IsPaused => Coordinator.IsPaused;

        public int? ListeningPort => HttpServer.Port;

        public string? ActiveProjectPath
        {
            get
            {
                lock (_lifecycleLock)
                {
                    return _activeProjectPath;
                }
            }
        }

        public bool ExecuteArcPyEnabled
        {
            get => Coordinator.ExecuteArcPyEnabled;
            set
            {
                Coordinator.ExecuteArcPyEnabled = value;
                NotifyStateChanged();
            }
        }

        protected override bool Initialize()
        {
            ProjectOpenedEvent.Subscribe(OnProjectOpened);
            ProjectClosedEvent.Subscribe(OnProjectClosed);
            ApplicationClosingEvent.Subscribe(OnApplicationClosing);

            UpdateActiveProjectPath(GetCurrentProjectPath());
            return base.Initialize();
        }

        protected override void Uninitialize()
        {
            ProjectOpenedEvent.Unsubscribe(OnProjectOpened);
            ProjectClosedEvent.Unsubscribe(OnProjectClosed);
            ApplicationClosingEvent.Unsubscribe(OnApplicationClosing);

            Disconnect();
            base.Uninitialize();
        }

        protected override bool CanUnload()
        {
            Disconnect();
            return true;
        }

        public void Connect()
        {
            lock (_lifecycleLock)
            {
                if (_isConnected)
                {
                    return;
                }

                _activeProjectPath = GetCurrentProjectPath();
                Coordinator.SetActiveProjectPath(_activeProjectPath);
                Coordinator.SetPaused(false);

                string token = BridgeDiscovery.GenerateToken();
                int port = HttpServer.Start(token);

                BridgeDiscovery.WriteDiscoveryFile(
                    port: port,
                    pid: Environment.ProcessId,
                    token: token,
                    state: "connected",
                    projectPath: _activeProjectPath);

                _isConnected = true;
            }

            NotifyStateChanged();
        }

        public void Disconnect()
        {
            lock (_lifecycleLock)
            {
                if (!_isConnected)
                {
                    BridgeDiscovery.DeleteIfOwned(Environment.ProcessId);
                    return;
                }

                Coordinator.CancelCurrentCommand();
                HttpServer.Stop();
                BridgeDiscovery.DeleteIfOwned(Environment.ProcessId);
                _isConnected = false;
                Coordinator.SetPaused(false);
            }

            NotifyStateChanged();
        }

        public void TogglePause()
        {
            lock (_lifecycleLock)
            {
                if (!_isConnected || !HttpServer.Port.HasValue || string.IsNullOrEmpty(HttpServer.Token))
                {
                    return;
                }

                bool nextPaused = !Coordinator.IsPaused;
                Coordinator.SetPaused(nextPaused);

                BridgeDiscovery.WriteDiscoveryFile(
                    port: HttpServer.Port.Value,
                    pid: Environment.ProcessId,
                    token: HttpServer.Token!,
                    state: nextPaused ? "paused" : "connected",
                    projectPath: _activeProjectPath);
            }

            NotifyStateChanged();
        }

        public void CancelRunningCommand()
        {
            Coordinator.CancelCurrentCommand();
        }

        private void OnProjectOpened(ProjectEventArgs args)
        {
            UpdateActiveProjectPath(args?.Project?.URI ?? GetCurrentProjectPath());
        }

        private void OnProjectClosed(ProjectEventArgs args)
        {
            UpdateActiveProjectPath(null);
        }

        private Task OnApplicationClosing(CancelEventArgs args)
        {
            Disconnect();
            return Task.CompletedTask;
        }

        private void UpdateActiveProjectPath(string? projectPath)
        {
            lock (_lifecycleLock)
            {
                _activeProjectPath = string.IsNullOrWhiteSpace(projectPath) ? null : projectPath;
                Coordinator.SetActiveProjectPath(_activeProjectPath);

                if (_isConnected && HttpServer.Port.HasValue && !string.IsNullOrEmpty(HttpServer.Token))
                {
                    BridgeDiscovery.WriteDiscoveryFile(
                        port: HttpServer.Port.Value,
                        pid: Environment.ProcessId,
                        token: HttpServer.Token!,
                        state: Coordinator.IsPaused ? "paused" : "connected",
                        projectPath: _activeProjectPath);
                }
            }

            NotifyStateChanged();
        }

        private static string? GetCurrentProjectPath()
        {
            try
            {
                string? uri = Project.Current?.URI;
                return string.IsNullOrWhiteSpace(uri) ? null : uri;
            }
            catch
            {
                return null;
            }
        }

        private void NotifyStateChanged()
        {
            StateChanged?.Invoke();
        }
    }
}
