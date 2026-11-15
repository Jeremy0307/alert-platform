namespace AlertPlatform.Agent;

public sealed class EnrollmentService
{
    private readonly AlertPlatformApiClient _api;
    private readonly CredentialStore _store;

    public EnrollmentService(
        AlertPlatformApiClient api,
        CredentialStore store)
    {
        _api = api;
        _store = store;
    }

    public async Task EnrollAsync(CancellationToken cancellationToken)
    {
        Console.WriteLine("=== ALERT PLATFORM : ENROLEMENT ===");
        Console.WriteLine($"Ordinateur : {Environment.MachineName}");
        Console.Write("Code temporaire : ");

        var code = Console.ReadLine()?.Trim();

        if (string.IsNullOrWhiteSpace(code))
            throw new InvalidOperationException("Code obligatoire.");

        var credential = await _api.EnrollAsync(
            code,
            Environment.MachineName,
            cancellationToken
        );

        _store.Save(credential);

        Console.WriteLine();
        Console.WriteLine("Enrôlement réussi !");
        Console.WriteLine($"Ordinateur : {credential.Hostname}");
        Console.WriteLine($"Identifiant : {credential.DeviceId}");
        Console.WriteLine("Jeton enregistré et chiffré avec DPAPI.");
        Console.WriteLine("Le jeton n'est pas affiché.");
    }
}
