using System.Security.Cryptography;
using System.Text.Json;

namespace AlertPlatform.Agent;

public sealed class CredentialStore
{
    private readonly string _path = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData),
        "AlertPlatform",
        "device.dat"
    );

    public void Save(DeviceCredential credential)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(_path)!);

        var json = JsonSerializer.SerializeToUtf8Bytes(credential);
        var encrypted = ProtectedData.Protect(
            json,
            null,
            DataProtectionScope.LocalMachine
        );

        File.WriteAllBytes(_path, encrypted);
    }

    public DeviceCredential? Load()
    {
        if (!File.Exists(_path))
            return null;

        var encrypted = File.ReadAllBytes(_path);
        var json = ProtectedData.Unprotect(
            encrypted,
            null,
            DataProtectionScope.LocalMachine
        );

        return JsonSerializer.Deserialize<DeviceCredential>(json);
    }
}
