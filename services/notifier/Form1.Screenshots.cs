using System.Drawing.Imaging;

namespace AlertPlatform.Notifier;

public sealed partial class Form1
{
    public void CaptureScreenshots(string outputDirectory)
    {
        Directory.CreateDirectory(outputDirectory);

        var examples = new[]
        {
            new DeviceMessage
            {
                Priority = "info",
                Title = "Services informatiques rétablis",
                Body = "Les services sont de nouveau disponibles.\n\nVous pouvez reprendre votre activité normalement."
            },
            new DeviceMessage
            {
                Priority = "important",
                Title = "Maintenance informatique programmée",
                Body = "Une maintenance est prévue ce soir de 18h à 20h.\n\nMerci de sauvegarder vos documents avant de quitter votre poste."
            },
            new DeviceMessage
            {
                Priority = "urgent",
                Title = "Incident réseau en cours",
                Body = "Un incident affecte actuellement l'accès aux applications internes.\n\nNotre équipe informatique intervient pour rétablir les services.\n\nMerci de ne pas redémarrer votre ordinateur."
            }
        };

        foreach (var message in examples)
        {
            UpdateNotificationUI(message);
            ShowNotificationOnTop();

            Application.DoEvents();
            Refresh();
            Application.DoEvents();

            using var bitmap = new Bitmap(Width, Height);
            DrawToBitmap(bitmap, new Rectangle(0, 0, Width, Height));

            bitmap.Save(
                Path.Combine(outputDirectory, $"notification-{message.Priority}.png"),
                ImageFormat.Png
            );

            Hide();
        }
    }
}