using System;
using System.IO;
using System.Security.AccessControl;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ArcGISProMCP.Bridge
{
    internal sealed class BridgeDiscoveryDocument
    {
        [JsonPropertyName("port")]
        public int Port { get; set; }

        [JsonPropertyName("pid")]
        public int Pid { get; set; }

        [JsonPropertyName("token")]
        public string Token { get; set; } = string.Empty;

        [JsonPropertyName("state")]
        public string State { get; set; } = "connected";

        [JsonPropertyName("project_path")]
        public string? ProjectPath { get; set; }

        [JsonPropertyName("updated_at")]
        public string UpdatedAt { get; set; } = string.Empty;
    }

    internal static class BridgeDiscovery
    {
        private static readonly JsonSerializerOptions JsonOptions = new()
        {
            WriteIndented = true,
            DefaultIgnoreCondition = JsonIgnoreCondition.Never,
        };

        public static string DiscoveryDirectory =>
            Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "ArcGISProMCP");

        public static string DiscoveryFilePath =>
            Path.Combine(DiscoveryDirectory, "bridge.json");

        public static string GenerateToken()
        {
            byte[] bytes = RandomNumberGenerator.GetBytes(32);
            return Convert.ToHexString(bytes).ToLowerInvariant();
        }

        public static void WriteDiscoveryFile(
            int port,
            int pid,
            string token,
            string state,
            string? projectPath)
        {
            EnsureSecureDirectory(DiscoveryDirectory);

            var doc = new BridgeDiscoveryDocument
            {
                Port = port,
                Pid = pid,
                Token = token,
                State = state,
                ProjectPath = string.IsNullOrWhiteSpace(projectPath) ? null : projectPath,
                UpdatedAt = DateTimeOffset.UtcNow.ToString("O"),
            };

            string json = JsonSerializer.Serialize(doc, JsonOptions);
            string tmpPath = DiscoveryFilePath + ".tmp";

            File.WriteAllText(tmpPath, json, new UTF8Encoding(encoderShouldEmitUTF8Identifier: false));
            ApplyUserOnlyFileAcl(tmpPath);
            File.Move(tmpPath, DiscoveryFilePath, overwrite: true);
            ApplyUserOnlyFileAcl(DiscoveryFilePath);
        }

        public static void DeleteIfOwned(int currentPid)
        {
            try
            {
                string path = DiscoveryFilePath;
                if (!File.Exists(path))
                {
                    return;
                }

                string raw = File.ReadAllText(path, Encoding.UTF8);
                var doc = JsonSerializer.Deserialize<BridgeDiscoveryDocument>(raw);
                if (doc != null && doc.Pid == currentPid)
                {
                    File.Delete(path);
                }
            }
            catch
            {
                // Best-effort cleanup; never throw during disconnect or shutdown.
            }
        }

        private static void EnsureSecureDirectory(string dirPath)
        {
            if (!Directory.Exists(dirPath))
            {
                Directory.CreateDirectory(dirPath);
            }

            try
            {
                SecurityIdentifier? userSid = WindowsIdentity.GetCurrent().User;
                if (userSid == null)
                {
                    return;
                }

                var dirInfo = new DirectoryInfo(dirPath);
                var security = new DirectorySecurity();
                security.SetAccessRuleProtection(isProtected: true, preserveInheritance: false);
                security.AddAccessRule(new FileSystemAccessRule(
                    userSid,
                    FileSystemRights.FullControl,
                    InheritanceFlags.ContainerInherit | InheritanceFlags.ObjectInherit,
                    PropagationFlags.None,
                    AccessControlType.Allow));
                dirInfo.SetAccessControl(security);
            }
            catch
            {
                // Ignore ACL errors on filesystems that do not support NTFS ACLs.
            }
        }

        private static void ApplyUserOnlyFileAcl(string filePath)
        {
            try
            {
                SecurityIdentifier? userSid = WindowsIdentity.GetCurrent().User;
                if (userSid == null)
                {
                    return;
                }

                var fileInfo = new FileInfo(filePath);
                var security = new FileSecurity();
                security.SetAccessRuleProtection(isProtected: true, preserveInheritance: false);
                security.AddAccessRule(new FileSystemAccessRule(
                    userSid,
                    FileSystemRights.FullControl,
                    AccessControlType.Allow));
                fileInfo.SetAccessControl(security);
            }
            catch
            {
                // Ignore ACL errors on filesystems that do not support NTFS ACLs.
            }
        }
    }
}
