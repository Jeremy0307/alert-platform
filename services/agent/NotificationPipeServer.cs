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

                await JsonSerializer.SerializeAsync(
                    pipe,
                    snapshot,
                    cancellationToken: cancellationToken
                );

                await pipe.FlushAsync(cancellationToken);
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
            PipeDirection.Out,
            1,
            PipeTransmissionMode.Byte,
            PipeOptions.Asynchronous,
            0,
            0,
            security
        );
    }
}
