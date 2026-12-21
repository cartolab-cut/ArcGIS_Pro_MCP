using System;
using System.Collections.ObjectModel;
using System.Windows.Input;
using ArcGIS.Desktop.Framework;
using ArcGIS.Desktop.Framework.Contracts;
using ArcGISProMCP.Bridge;

namespace ArcGISProMCP
{
    internal sealed class LiveBridgeDockpaneViewModel : DockPane
    {
        private const string DockPaneId = "ArcGISProMCP_LiveBridgeDockpane";
        private const int MaxLogEntries = 500;

        private readonly ArcGISProMCPModule _module;
        private bool _isBusy;

        public ObservableCollection<BridgeCommandLogEntry> CommandLog { get; } = new();

        public ICommand ToggleConnectionCommand { get; }
        public ICommand TogglePauseCommand { get; }
        public ICommand CancelCommand { get; }
        public ICommand ClearLogCommand { get; }

        public LiveBridgeDockpaneViewModel()
        {
            _module = ArcGISProMCPModule.Current;

            ToggleConnectionCommand = new RelayCommand(ExecuteToggleConnection, () => true);
            TogglePauseCommand = new RelayCommand(ExecuteTogglePause, () => IsConnected);
            CancelCommand = new RelayCommand(ExecuteCancel, () => IsConnected && IsBusy);
            ClearLogCommand = new RelayCommand(() => CommandLog.Clear(), () => CommandLog.Count > 0);

            _module.StateChanged += OnModuleStateChanged;
            _module.Coordinator.CommandLogged += OnCommandLogged;
            _module.Coordinator.BusyStateChanged += OnBusyStateChanged;
        }

        public bool IsConnected => _module.IsConnected;

        public bool IsPaused => _module.IsPaused;

        public new bool IsBusy
        {
            get => _isBusy;
            private set
            {
                if (SetProperty(ref _isBusy, value))
                {
                    NotifyPropertyChanged(nameof(CancelButtonText));
                }
            }
        }

        public string StatusText => !IsConnected
            ? "Disconnected"
            : (IsPaused ? "Paused (HTTP 423)" : (IsBusy ? "Connected (Running)" : "Connected"));

        public string EndpointText => IsConnected && _module.ListeningPort.HasValue
            ? $"127.0.0.1:{_module.ListeningPort.Value}"
            : "Not listening";

        public string ActiveProjectText => string.IsNullOrWhiteSpace(_module.ActiveProjectPath)
            ? "(No active .aprx project)"
            : _module.ActiveProjectPath!;

        public string ConnectButtonText => IsConnected ? "Disconnect" : "Connect";

        public string PauseButtonText => IsPaused ? "Resume" : "Pause";

        public string CancelButtonText => IsBusy ? "Cancel Running" : "Cancel";

        public bool ExecuteArcPyEnabled
        {
            get => _module.ExecuteArcPyEnabled;
            set
            {
                if (_module.ExecuteArcPyEnabled != value)
                {
                    _module.ExecuteArcPyEnabled = value;
                    NotifyPropertyChanged(nameof(ExecuteArcPyEnabled));
                }
            }
        }

        internal static void Show()
        {
            DockPane pane = FrameworkApplication.DockPaneManager.Find(DockPaneId);
            pane?.Activate();
        }

        private void ExecuteToggleConnection()
        {
            if (_module.IsConnected)
            {
                _module.Disconnect();
            }
            else
            {
                _module.Connect();
            }
        }

        private void ExecuteTogglePause()
        {
            _module.TogglePause();
        }

        private void ExecuteCancel()
        {
            _module.CancelRunningCommand();
        }

        private void OnModuleStateChanged()
        {
            DispatchToUi(() =>
            {
                NotifyPropertyChanged(nameof(IsConnected));
                NotifyPropertyChanged(nameof(IsPaused));
                NotifyPropertyChanged(nameof(StatusText));
                NotifyPropertyChanged(nameof(EndpointText));
                NotifyPropertyChanged(nameof(ActiveProjectText));
                NotifyPropertyChanged(nameof(ConnectButtonText));
                NotifyPropertyChanged(nameof(PauseButtonText));
                NotifyPropertyChanged(nameof(ExecuteArcPyEnabled));
            });
        }

        private void OnBusyStateChanged(bool busy)
        {
            DispatchToUi(() =>
            {
                IsBusy = busy;
                NotifyPropertyChanged(nameof(StatusText));
            });
        }

        private void OnCommandLogged(BridgeCommandLogEntry entry)
        {
            DispatchToUi(() =>
            {
                CommandLog.Insert(0, entry);
                while (CommandLog.Count > MaxLogEntries)
                {
                    CommandLog.RemoveAt(CommandLog.Count - 1);
                }
            });
        }

        private static void DispatchToUi(Action action)
        {
            var dispatcher = FrameworkApplication.Current?.Dispatcher;
            if (dispatcher == null || dispatcher.CheckAccess())
            {
                action();
            }
            else
            {
                dispatcher.BeginInvoke(action);
            }
        }
    }

    internal sealed class LiveBridgeDockpane_ShowButton : Button
    {
        protected override void OnClick()
        {
            LiveBridgeDockpaneViewModel.Show();
        }
    }
}
