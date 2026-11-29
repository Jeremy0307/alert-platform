# AlertPlatform - Screenshot tools

Automated screenshot generation for the web interface and Windows notifications.

## Web interface

Prerequisites: Node.js 24 and a running AlertPlatform web interface.

From the repository root:

```powershell
cd tools/screenshots
npm ci
npx playwright install chromium
$env:ALERT_PLATFORM_URL = "http://127.0.0.1:3000"
npm run capture
cd ../..
```

The screenshot tool uses simulated API responses and does not modify the application database.

## Windows notifications

From the repository root:

```powershell
dotnet build services/notifier/AlertPlatform.Notifier.csproj -c Release

$output = (Resolve-Path "docs/screenshots").Path

dotnet services/notifier/bin/Release/net8.0-windows/AlertPlatform.Notifier.dll --screenshots "$output"
```

Screenshot mode does not connect to the Windows agent.

## Output

Generated screenshots are stored in `docs/screenshots/`.
