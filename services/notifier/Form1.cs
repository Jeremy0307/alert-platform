using System.IO.Pipes;
using System.Text;
using System.Text.Json;

namespace AlertPlatform.Notifier;

public sealed partial class Form1 : Form
{
    private const string PipeName = "AlertPlatform.Notifications.v1";

    private readonly System.Windows.Forms.Timer _timer = new();
    private readonly HashSet<Guid> _seen = new();
    private readonly string _seenPath = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "AlertPlatform",
        "seen.json"
    );

    private bool _polling;
    private readonly Queue<DeviceMessage> _pending = new();
    private readonly HashSet<Guid> _queued = new();
    private bool _displaying;
    private readonly HashSet<Guid> _pendingConfirmations = new();

    private readonly string _pendingPath = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
        "AlertPlatform",
        "display-pending.json"
    );

    private readonly System.Windows.Forms.Timer _hideTimer = new()
    {
        Interval = 10000
    };

    public Form1()
    {
        InitializeComponent();

        Text = "Alert Platform";
        Width = 380;
        Height = 160;
        StartPosition = FormStartPosition.Manual;
        ShowInTaskbar = false;
        Opacity = 0;

        TopMost = true;

        var area = Screen.PrimaryScreen!.WorkingArea;
        Location = new Point(area.Right - Width - 20, area.Bottom - Height - 20);

        Controls.Clear();

        var label = new Label
        {
            Name = "MessageLabel",
            Dock = DockStyle.Fill,
            Text = "Alert Platform - En attente d'alertes...",
            TextAlign = ContentAlignment.MiddleCenter,
            Padding = new Padding(15),
            Font = new Font("Segoe UI", 11)
        };

        Controls.Add(label);

        LoadSeen();
        LoadPendingConfirmations();



        _hideTimer.Tick += (_, _) =>
        {
            _hideTimer.Stop();
            Opacity = 0;
            _displaying = false;
            _ = ShowNextAsync();
        };

        _timer.Interval = 5000;
        _timer.Tick += async (_, _) => await PollAsync();
        _timer.Start();

        Shown += async (_, _) => await PollAsync();
    }

    private void LoadSeen()
    {
        if (!File.Exists(_seenPath))
            return;

        try
        {
            var ids = JsonSerializer.Deserialize<List<Guid>>(
                File.ReadAllText(_seenPath)
            );

            foreach (var id in ids ?? new List<Guid>())
                _seen.Add(id);
        }
        catch (JsonException)
        {
            // Le fichier sera recréé après une notification.
        }
    }

    private void SaveSeen()
    {
        Directory.CreateDirectory(Path.GetDirectoryName(_seenPath)!);

        var temporaryPath = _seenPath + ".tmp";

        File.WriteAllText(
            temporaryPath,
            JsonSerializer.Serialize(_seen)
        );

        File.Move(temporaryPath, _seenPath, overwrite: true);
    }

    private void LoadPendingConfirmations()
    {
        if (!File.Exists(_pendingPath))
            return;

        try
        {
            var ids = JsonSerializer.Deserialize<List<Guid>>(
                File.ReadAllText(_pendingPath)
            );

            foreach (var id in ids ?? new List<Guid>())
                _pendingConfirmations.Add(id);
        }
        catch (JsonException)
        {
            // Ne pas supprimer automatiquement un fichier illisible.
        }
    }

    private void SavePendingConfirmations()
    {
        Directory.CreateDirectory(Path.GetDirectoryName(_pendingPath)!);

        var temporaryPath = _pendingPath + ".tmp";

        File.WriteAllText(
            temporaryPath,
            JsonSerializer.Serialize(_pendingConfirmations)
        );

        File.Move(temporaryPath, _pendingPath, overwrite: true);
    }

    private async Task PollAsync()
    {
        if (_polling)
            return;

        _polling = true;

        try
        {
            using var pipe = new NamedPipeClientStream(
                ".",
                PipeName,
                PipeDirection.InOut,
                PipeOptions.Asynchronous
            );

            using var timeout = new CancellationTokenSource(
                TimeSpan.FromSeconds(30)
            );

            await pipe.ConnectAsync(timeout.Token);

            using var reader = new StreamReader(
                pipe,
                new UTF8Encoding(false),
                detectEncodingFromByteOrderMarks: false,
                bufferSize: 1024,
                leaveOpen: true
            );

            var jsonLine = await reader.ReadLineAsync(timeout.Token);

            if (jsonLine is null)
                return;

            var messages = JsonSerializer.Deserialize<List<DeviceMessage>>(
                jsonLine,
                new JsonSerializerOptions { PropertyNameCaseInsensitive = true }
            );

            // Le service attend des confirmations sous forme de lignes.
            using var writer = new StreamWriter(
                pipe,
                new UTF8Encoding(false),
                bufferSize: 1024,
                leaveOpen: true
            )
            {
                AutoFlush = true
            };

            foreach (var message in messages ?? new List<DeviceMessage>())
            {
                if (_seen.Contains(message.Id) || !_queued.Add(message.Id))
                    continue;

                _pending.Enqueue(message);
            }

            await ShowNextAsync();

            foreach (var id in _pendingConfirmations.ToArray())
            {
                await writer.WriteLineAsync(id.ToString("D"));

                var response = await reader.ReadLineAsync(timeout.Token);

                if (response != $"OK {id:D}")
                    break;

                _pendingConfirmations.Remove(id);
                SavePendingConfirmations();
            }
        }
        catch (OperationCanceledException)
        {
            // Le service n'a pas répondu dans le délai.
        }
        catch (IOException)
        {
            // Le canal est temporairement indisponible.
        }
        finally
        {
            _polling = false;
        }
    }

    private Task ShowNextAsync()
    {
        if (_displaying || _pending.Count == 0)
            return Task.CompletedTask;

        var message = _pending.Dequeue();
        _queued.Remove(message.Id);

        var label = Controls["MessageLabel"] as Label;
        if (label is null)
            return Task.CompletedTask;

        label.Text = $"{message.Title}{Environment.NewLine}{Environment.NewLine}{message.Body}";

        Opacity = 1;
        Show();
        Activate();

        _displaying = true;
        _hideTimer.Stop();
        _hideTimer.Start();

        // Confirmation uniquement après présentation de la notification.
        _pendingConfirmations.Add(message.Id);
        SavePendingConfirmations();

        _seen.Add(message.Id);
        SaveSeen();

        return Task.CompletedTask;
    }

    private sealed class DeviceMessage
    {
        public Guid Id { get; set; }
        public string Title { get; set; } = "";
        public string Body { get; set; } = "";
        public string Priority { get; set; } = "";
    }
}



