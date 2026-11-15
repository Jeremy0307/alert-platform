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

        _hideTimer.Tick += (_, _) =>
        {
            _hideTimer.Stop();
            Opacity = 0;
        };

        _hideTimer.Tick += (_, _) =>
        {
            _hideTimer.Stop();
    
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

        File.WriteAllText(
            _seenPath,
            JsonSerializer.Serialize(_seen)
        );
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
                PipeDirection.In,
                PipeOptions.Asynchronous
            );

            using var timeout = new CancellationTokenSource(
                TimeSpan.FromSeconds(3)
            );

            await pipe.ConnectAsync(timeout.Token);

            var messages = await JsonSerializer.DeserializeAsync<
                List<DeviceMessage>
            >(pipe, new JsonSerializerOptions { PropertyNameCaseInsensitive = true }, timeout.Token);

            foreach (var message in messages ?? new List<DeviceMessage>())
            {
                if (!_seen.Add(message.Id))
                    continue;

                var label = Controls["MessageLabel"] as Label;

                if (label is not null)
                {
                    label.Text = $"{message.Title}\n\n{message.Body}";
                }

                Opacity = 1;
                Show();
                Activate();

                _hideTimer.Stop();
                _hideTimer.Start();

                SaveSeen();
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

    private sealed class DeviceMessage
    {
        public Guid Id { get; set; }
        public string Title { get; set; } = "";
        public string Body { get; set; } = "";
        public string Priority { get; set; } = "";
    }
}



