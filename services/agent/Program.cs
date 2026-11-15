using AlertPlatform.Agent;

var enrollMode = args.Any(a =>
    a.Equals("--enroll", StringComparison.OrdinalIgnoreCase));

var hostArgs = args
    .Where(a => !a.Equals("--enroll", StringComparison.OrdinalIgnoreCase))
    .ToArray();

var builder = Host.CreateApplicationBuilder(hostArgs);

// Support du véritable service Windows.
builder.Services.AddWindowsService(options =>
{
    options.ServiceName = "Alert Platform Agent";
});

var apiUrl = builder.Configuration["Agent:ApiBaseUrl"]
    ?? throw new InvalidOperationException("Agent:ApiBaseUrl manquant.");

builder.Services.AddSingleton(new AlertPlatformApiClient(apiUrl));
builder.Services.AddSingleton<CredentialStore>();
builder.Services.AddSingleton<EnrollmentService>();
builder.Services.AddSingleton<NotificationPipeServer>();
builder.Services.AddHostedService<Worker>();

var app = builder.Build();

if (enrollMode)
{
    await app.Services.GetRequiredService<EnrollmentService>()
        .EnrollAsync(CancellationToken.None);
    return;
}

await app.RunAsync();

