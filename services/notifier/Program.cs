namespace AlertPlatform.Notifier;

static class Program
{
    [STAThread]
    static void Main(string[] args)
    {
        ApplicationConfiguration.Initialize();

        if (args.Length == 2 && args[0] == "--screenshots")
        {
            using var form = new Form1(screenshotMode: true);
            form.CaptureScreenshots(args[1]);
            return;
        }

        Application.Run(new Form1());
    }
}