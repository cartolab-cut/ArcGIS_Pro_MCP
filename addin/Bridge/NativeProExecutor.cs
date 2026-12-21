using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using ArcGIS.Desktop.Core;
using ArcGIS.Desktop.Framework.Threading.Tasks;
using ArcGIS.Desktop.Mapping;

namespace ArcGISProMCP.Bridge
{
    internal sealed class NativeProExecutor
    {
        public async Task<BridgeExecuteResponse> ExecuteAsync(
            BridgeExecuteRequest request,
            CancellationToken cancellationToken)
        {
            BridgeExecuteResponse? response = null;
            await QueuedTask.Run((Action)(() =>
            {
                cancellationToken.ThrowIfCancellationRequested();

                string tool = (request.ToolName ?? string.Empty).Trim().ToLowerInvariant();
                response = tool switch
                {
                    "get_active_map_state" or "inspect_active_map" => GetActiveMapState(),
                    "refresh_active_view" => RefreshActiveView(),
                    _ => new BridgeExecuteResponse
                    {
                        Success = false,
                        ErrorCode = "EXECUTION_ERROR",
                        Message = $"Unsupported native Pro command: '{request.ToolName}'.",
                        Undoable = false,
                    },
                };
            })).ConfigureAwait(false);

            return response!;
        }

        private static BridgeExecuteResponse GetActiveMapState()
        {
            MapView? activeView = MapView.Active;
            Map? activeMap = activeView?.Map;

            if (activeMap == null)
            {
                return new BridgeExecuteResponse
                {
                    Success = true,
                    Undoable = false,
                    Result = new
                    {
                        project_path = Project.Current?.URI,
                        has_active_map = false,
                        map_name = (string?)null,
                        layers = Array.Empty<object>(),
                    },
                };
            }

            var layers = new List<object>();
            foreach (Layer layer in activeMap.GetLayersAsFlattenedList())
            {
                layers.Add(new
                {
                    name = layer.Name,
                    uri = layer.URI,
                    visible = layer.IsVisible,
                    layer_type = layer.GetType().Name,
                    is_feature_layer = layer is FeatureLayer,
                    is_raster_layer = layer is RasterLayer,
                    is_group_layer = layer is GroupLayer,
                });
            }

            return new BridgeExecuteResponse
            {
                Success = true,
                Undoable = false,
                Result = new
                {
                    project_path = Project.Current?.URI,
                    has_active_map = true,
                    map_name = activeMap.Name,
                    spatial_reference = activeMap.SpatialReference != null
                        ? new
                        {
                            name = activeMap.SpatialReference.Name,
                            factory_code = activeMap.SpatialReference.Wkid,
                        }
                        : null,
                    layer_count = layers.Count,
                    layers,
                },
            };
        }

        private static BridgeExecuteResponse RefreshActiveView()
        {
            MapView? activeView = MapView.Active;
            if (activeView != null)
            {
                activeView.Redraw(true);
            }

            return new BridgeExecuteResponse
            {
                Success = true,
                Undoable = false,
                Result = new
                {
                    refreshed = activeView != null,
                    map_name = activeView?.Map?.Name,
                },
            };
        }
    }
}
