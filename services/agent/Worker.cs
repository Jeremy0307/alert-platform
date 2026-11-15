namespace AlertPlatform.Agent;

public sealed class Worker : BackgroundService
{
    private readonly ILogger<Worker> _logger;
    private readonly AlertPlatformApiClient _api;
    private readonly CredentialStore _store;
    private readonly NotificationPipeServer _pipeServer;

    public Worker(
        ILogger<Worker> logger,
        AlertPlatformApiClient api,
        CredentialStore store, NotificationPipeServer pipeServer)
    {
        _logger = logger;
        _api = api;
        _store = store;
        _pipeServer = pipeServer;
    }

    private static readonly string LogPath = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData),
        "AlertPlatform",
        "agent.log"
    );

    private static void WriteLog(string message)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(LogPath)!);
        File.AppendAllText(
            LogPath,
            $"{DateTimeOffset.Now:O} | {message}{Environment.NewLine}"
        );
    }
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        _pipeServer.MessageDisplayed += async (messageId, cancellationToken) =>
        {
            try
            {
                var currentCredential = _store.Load();

                if (currentCredential is null)
                {
                    throw new InvalidOperationException(
                        "Confirmation d'affichage impossible : appareil non enregistré."
                    );
                }

                await _api.ConfirmDisplayedAsync(
                    currentCredential,
                    messageId,
                    cancellationToken
                );

                _logger.LogInformation(
                    "Affichage confirmé au serveur : {Id}",
                    messageId
                );
            }
            catch (OperationCanceledException)
                when (cancellationToken.IsCancellationRequested)
            {
                throw;
            }
            catch (Exception ex)
            {
                _logger.LogWarning(
                    ex,
                    "Confirmation d'affichage échouée pour {Id}.",
                    messageId
                );
                throw;
            }
        };

        var pipeTask = _pipeServer.RunAsync(stoppingToken);
        var credential = _store.Load();

        if (credential is null)
        {
            _logger.LogError("Aucun poste enrôlé. Exécutez l'agent avec --enroll.");
            return;
        }

        _logger.LogInformation(
            "Agent démarré pour {Hostname} ({DeviceId})",
            credential.Hostname,
            credential.DeviceId
        );

        WriteLog("Agent démarré.");

        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                var lastSeen = await _api.HeartbeatAsync(
                    credential,
                    stoppingToken
                );

                _logger.LogInformation(
                    "Heartbeat accepté. Dernière connexion : {LastSeen}",
                    lastSeen
                );

                var messages = await _api.GetMessagesAsync(
                    credential,
                    stoppingToken
                );

                _logger.LogInformation(
                    "{Count} alerte(s) disponible(s) pour cet ordinateur.",
                    messages.Count
                );

                _pipeServer.UpdateMessages(messages);
                WriteLog($"Heartbeat OK | {messages.Count} alerte(s) disponible(s).");

                foreach (var message in messages)
                {
                    _logger.LogInformation(
                        "Alerte récupérée : {Title} | Priorité : {Priority} | ID : {Id}",
                        message.Title,
                        message.Priority,
                        message.Id
                    );

                    try
                    {
                        await _api.ConfirmReceivedAsync(
                            credential,
                            message.Id,
                            stoppingToken
                        );

                        _logger.LogInformation(
                            "Réception confirmée au serveur : {Id}",
                            message.Id
                        );
                    }
                    catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
                    {
                        throw;
                    }
                    catch (Exception ex)
                    {
                        _logger.LogWarning(
                            ex,
                            "Confirmation de réception échouée pour {Id}. Nouvelle tentative au prochain cycle.",
                            message.Id
                        );
                    }
                }
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (HttpRequestException ex)
            {
                WriteLog($"Erreur HTTP : {ex.Message}");
                _logger.LogWarning(
                    "API inaccessible ou authentification refusée : {Error}",
                    ex.Message
                );
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Erreur pendant le heartbeat.");
            }

            await Task.Delay(TimeSpan.FromSeconds(60), stoppingToken);
        }
    }
}



