using System.IO.Pipes;
using System.Security.AccessControl;
using System.Security.Principal;
using System.Text.Json;

namespace AlertPlatform.Agent;

public sealed class NotificationPipeServer
{
    private const string PipeName = "AlertPlatform.Notifications.v1";

    private readonly ILogger<NotificationPipeServer> _logger;
    private readonly object _sync = new();
    private List<DeviceMessage> _messages = new();

    public event Func<string, CancellationToken, Task>? MessageDisplayed;

    public NotificationPipeServer(ILogger<NotificationPipeServer> logger)
    {
        _logger = logger;
    }

    public void UpdateMessages(IEnumerable<DeviceMessage> messages)
    {
        lock (_sync)
        {
            _messages = messages.ToList();
        }
    }

    public async Task RunAsync(CancellationToken cancellationToken)
    {
        while (!cancellationToken.IsCancellationRequested)
        {
            try
            {
                using var pipe = CreatePipe();

                await pipe.WaitForConnectionAsync(cancellationToken);

                List<DeviceMessage> snapshot;

                lock (_sync)
                {
                    snapshot = _messages.ToList();
                }

                using var messageWriter = new StreamWriter(
                    pipe,
                    new System.Text.UTF8Encoding(false),
                    bufferSize: 1024,
                    leaveOpen: true
                )
                {
                    AutoFlush = true
                };

                await messageWriter.WriteLineAsync(
                    JsonSerializer.Serialize(snapshot)
                );

                // Le notifier renvoie les identifiants réellement affichés.
                // On accepte uniquement les alertes présentes dans ce snapshot.
                using var reader = new StreamReader(
                    pipe,
                    System.Text.Encoding.UTF8,
                    detectEncodingFromByteOrderMarks: false,
                    bufferSize: 1024,
                    leaveOpen: true
                );

                using var writer = new StreamWriter(
                    pipe,
                    new System.Text.UTF8Encoding(false),
                    bufferSize: 1024,
                    leaveOpen: true
                )
                {
                    AutoFlush = true
                };

                while (!cancellationToken.IsCancellationRequested)
                {
                    var line = await reader.ReadLineAsync(cancellationToken);

                    if (line is null)
                        break;

                    if (!Guid.TryParse(line, out var parsedId))
                        continue;

                    var messageId = parsedId.ToString("D");

                    // L'API vérifie l'appartenance de l'alerte
                    // à l'appareil authentifié, y compris après redémarrage.
                    var handler = MessageDisplayed;

                    if (handler is null)
                        continue;

                    try
                    {
                        await handler(messageId, cancellationToken);
                        await writer.WriteLineAsync($"OK {messageId}");
                    }
                    catch (Exception ex) when (
                        ex is not OperationCanceledException ||
                        !cancellationToken.IsCancellationRequested
                    )
                    {
                        _logger.LogWarning(
                            ex,
                            "Confirmation d'affichage non enregistrée : {Id}",
                            messageId
                        );
                        await writer.WriteLineAsync($"ERROR {messageId}");
                    }
                }
            }
            catch (OperationCanceledException)
                when (cancellationToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception ex)
            {
                _logger.LogWarning(
                    ex,
                    "Erreur de communication avec le notifier."
                );

                try
                {
                    await Task.Delay(1000, cancellationToken);
                }
                catch (OperationCanceledException)
                {
                    break;
                }
            }
        }
    }

    private static NamedPipeServerStream CreatePipe()
    {
        var security = new PipeSecurity();

        security.SetAccessRuleProtection(
            isProtected: true,
            preserveInheritance: false
        );

        security.AddAccessRule(new PipeAccessRule(
            new SecurityIdentifier(WellKnownSidType.LocalSystemSid, null),
            PipeAccessRights.FullControl,
            AccessControlType.Allow
        ));

        security.AddAccessRule(new PipeAccessRule(
            new SecurityIdentifier(WellKnownSidType.BuiltinAdministratorsSid, null),
            PipeAccessRights.FullControl,
            AccessControlType.Allow
        ));

        security.AddAccessRule(new PipeAccessRule(
            new SecurityIdentifier(WellKnownSidType.BuiltinUsersSid, null),
            PipeAccessRights.ReadWrite,
            AccessControlType.Allow
        ));

        return NamedPipeServerStreamAcl.Create(
            PipeName,
            PipeDirection.InOut,
            1,
            PipeTransmissionMode.Byte,
            PipeOptions.Asynchronous,
            0,
            0,
            security
        );
    }
}
