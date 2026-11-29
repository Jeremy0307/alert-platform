using System.Drawing.Drawing2D;

namespace AlertPlatform.Notifier;

public sealed partial class Form1
{
    private readonly Color _brandColor = Color.FromArgb(79, 70, 229);
    private Panel _accentBar = null!;
    private Label _priorityLabel = null!;
    private Label _titleLabel = null!;
    private TextBox _bodyLabel = null!;

    [System.Runtime.InteropServices.DllImport("user32.dll", SetLastError = true)]
    private static extern bool SetWindowPos(
        IntPtr hWnd, IntPtr hWndInsertAfter,
        int x, int y, int cx, int cy, uint flags);

    protected override CreateParams CreateParams
    {
        get
        {
            var parameters = base.CreateParams;
            parameters.ClassStyle |= 0x00020000;
            return parameters;
        }
    }

    protected override bool ShowWithoutActivation => true;

    private void ShowNotificationOnTop()
    {
        Opacity = 1;
        Show();

        SetWindowPos(
            Handle, new IntPtr(-1),
            0, 0, 0, 0, 0x0053
        );
    }

    private void InitializeNotificationUI()
    {
        FormBorderStyle = FormBorderStyle.None;
        ClientSize = new Size(400, 280);
        BackColor = Color.White;
        Font = new Font("Segoe UI", 10);
        DoubleBuffered = true;
        Resize += (_, _) => ApplyRoundedCorners();
        ApplyRoundedCorners();

        Controls.Clear();

        _accentBar = new Panel
        {
            Dock = DockStyle.Top,
            Height = 4,
            BackColor = _brandColor
        };

        var logo = new Panel
        {
            Location = new Point(16, 17),
            Size = new Size(26, 26)
        };

        logo.Paint += (_, e) =>
        {
            e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;
            e.Graphics.ScaleTransform(
                logo.Width / 64f,
                logo.Height / 64f
            );

            using var pen = new Pen(_brandColor, 10)
            {
                LineJoin = LineJoin.Round
            };

            e.Graphics.DrawLines(pen, new[]
            {
                new Point(12, 14),
                new Point(30, 32),
                new Point(12, 50)
            });

            e.Graphics.DrawLines(pen, new[]
            {
                new Point(30, 14),
                new Point(48, 32),
                new Point(30, 50)
            });
        };

        var brand = new Label
        {
            Text = "AlertPlatform",
            Location = new Point(49, 19),
            Size = new Size(230, 26),
            Font = new Font("Segoe UI Semibold", 11),
            ForeColor = Color.FromArgb(24, 24, 27)
        };

        var closeButton = new Button
        {
            Text = "\u00D7",
            Location = new Point(352, 12),
            Size = new Size(34, 34),
            FlatStyle = FlatStyle.Flat,
            BackColor = Color.White,
            ForeColor = Color.FromArgb(113, 113, 122),
            Font = new Font("Segoe UI", 16),
            Cursor = Cursors.Hand,
            TabStop = false
        };

        closeButton.FlatAppearance.BorderSize = 0;
        closeButton.Click += (_, _) => DismissNotification();

        _priorityLabel = new Label
        {
            Location = new Point(46, 62),
            Size = new Size(360, 22),
            Font = new Font("Segoe UI Semibold", 9),
            ForeColor = _brandColor
        };

        _titleLabel = new Label
        {
            Location = new Point(20, 90),
            Size = new Size(360, 44),
            Font = new Font("Segoe UI Semibold", 13),
            ForeColor = Color.FromArgb(24, 24, 27),
            AutoEllipsis = true
        };

        _bodyLabel = new TextBox
        {
            Location = new Point(20, 140),
            Size = new Size(360, 82),
            Font = new Font("Segoe UI", 10),
            ForeColor = Color.FromArgb(82, 82, 91),
            Multiline = true, ReadOnly = true, BorderStyle = BorderStyle.None, BackColor = Color.White, ScrollBars = ScrollBars.None, TabStop = false
        };

        var separator = new Panel
        {
            Name = "NotificationSeparator", Location = new Point(20, 234),
            Size = new Size(360, 1),
            BackColor = Color.FromArgb(228, 228, 231)
        };

        var footer = new Label
        {
            Name = "NotificationFooter", Text = "Communication interne",
            Location = new Point(20, 249),
            Size = new Size(240, 22),
            Font = new Font("Segoe UI", 9),
            ForeColor = Color.FromArgb(113, 113, 122)
        };

        var priorityIcon = new Panel
        {
            Name = "PriorityIcon",
            Location = new Point(20, 61),
            Size = new Size(20, 20)
        };

        priorityIcon.Paint += (_, e) =>
        {
            e.Graphics.SmoothingMode = SmoothingMode.AntiAlias;

            using var pen = new Pen(_priorityLabel.ForeColor, 1.6f)
            {
                LineJoin = LineJoin.Round
            };

            if (_priorityLabel.Text == "IMPORTANT")
            {
                e.Graphics.DrawPolygon(pen, new[]
                {
                    new Point(10, 2),
                    new Point(18, 17),
                    new Point(2, 17)
                });
            }
            else if (_priorityLabel.Text == "URGENT")
            {
                e.Graphics.DrawPolygon(pen, new[]
                {
                    new Point(6, 2), new Point(14, 2),
                    new Point(18, 6), new Point(18, 14),
                    new Point(14, 18), new Point(6, 18),
                    new Point(2, 14), new Point(2, 6)
                });
            }
            else
            {
                e.Graphics.DrawEllipse(pen, 2, 2, 16, 16);
            }

            if (_priorityLabel.Text == "INFORMATION")
            {
                e.Graphics.DrawLine(pen, 10, 9, 10, 14);
                e.Graphics.DrawEllipse(pen, 9.5f, 5, 1, 1);
            }
            else
            {
                e.Graphics.DrawLine(pen, 10, 6, 10, 11);
                e.Graphics.DrawEllipse(pen, 9.5f, 14, 1, 1);
            }
        };

        Controls.Add(priorityIcon);

        Controls.AddRange(new Control[]
        {
            _accentBar,
            logo,
            brand,
            closeButton,
            _priorityLabel,
            _titleLabel,
            _bodyLabel,
            separator,
            footer
        });
    }

    private void ApplyRoundedCorners()
    {
        const int diameter = 24;
        using var path = new GraphicsPath();

        path.AddArc(0, 0, diameter, diameter, 180, 90);
        path.AddArc(Width - diameter, 0, diameter, diameter, 270, 90);
        path.AddArc(Width - diameter, Height - diameter, diameter, diameter, 0, 90);
        path.AddArc(0, Height - diameter, diameter, diameter, 90, 90);
        path.CloseFigure();

        var previousRegion = Region;
        Region = new Region(path);
        previousRegion?.Dispose();
    }

    private void UpdateNotificationUI(DeviceMessage message)
    {
        var (label, color) = message.Priority.ToLowerInvariant() switch
        {
            "urgent" => ("URGENT", Color.FromArgb(220, 38, 38)),
            "important" => ("IMPORTANT", Color.FromArgb(217, 119, 6)),
            _ => ("INFORMATION", _brandColor)
        };

        _accentBar.BackColor = color;
        _priorityLabel.Text = label;
        _priorityLabel.ForeColor = color;
        Controls["PriorityIcon"]!.Invalidate();

        _titleLabel.Text = message.Title;
        _bodyLabel.Text = message.Body.Replace("\r\n", "\n").Replace("\r", "\n").Replace("\n", "\r\n");

        var titleSize = TextRenderer.MeasureText(
            message.Title, _titleLabel.Font,
            new Size(360, 0), TextFormatFlags.WordBreak
        );

        _titleLabel.Height = Math.Max(28, titleSize.Height);
        _bodyLabel.Top = _titleLabel.Bottom + 8;

        var bodySize = TextRenderer.MeasureText(
            _bodyLabel.Text, _bodyLabel.Font,
            new Size(335, 0), TextFormatFlags.WordBreak
        );

        _bodyLabel.Height = Math.Clamp(bodySize.Height + 10, 32, 220);

        _bodyLabel.ScrollBars = bodySize.Height + 10 > 220
            ? ScrollBars.Vertical
            : ScrollBars.None;

        _bodyLabel.SelectionStart = 0;
        _bodyLabel.SelectionLength = 0;
        _bodyLabel.ScrollToCaret();

        Controls["NotificationSeparator"]!.Top = _bodyLabel.Bottom + 12;
        Controls["NotificationFooter"]!.Top = _bodyLabel.Bottom + 24;

        ClientSize = new Size(400, _bodyLabel.Bottom + 56);

        var area = Screen.PrimaryScreen!.WorkingArea;

        Location = new Point(
            area.Right - Width - 20,
            area.Bottom - Height - 20
        );
    }

    private void DismissNotification()
    {
        _hideTimer.Stop();
        Hide();
        _displaying = false;
        _ = ShowNextAsync();
    }
}