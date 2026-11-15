using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json.Serialization;

namespace AlertPlatform.Agent;

public sealed class AlertPlatformApiClient : IDisposable
{
    private readonly HttpClient _http = new();

    public AlertPlatformApiClient(string baseUrl)
    {
        _http.BaseAddress = new Uri(baseUrl.TrimEnd('/') + "/");
        _http.Timeout = TimeSpan.FromSeconds(15);
    }

    public async Task<DeviceCredential> EnrollAsync(
        string code,
        string hostname,
        CancellationToken cancellationToken)
    {
        using var response = await _http.PostAsJsonAsync(
            "devices/enroll",
            new EnrollmentRequest
            {
                EnrollmentCode = code,
                Hostname = hostname
            },
            cancellationToken
        );

        response.EnsureSuccessStatusCode();

        var result = await response.Content.ReadFromJsonAsync<EnrollmentResponse>(
            cancellationToken: cancellationToken
        );

        if (result is null || string.IsNullOrWhiteSpace(result.DeviceToken))
            throw new InvalidOperationException("Réponse d'enrôlement invalide.");

        return new DeviceCredential
        {
            DeviceId = result.DeviceId,
            Hostname = result.Hostname,
            DeviceToken = result.DeviceToken
        };
    }

    public async Task<string?> HeartbeatAsync(
        DeviceCredential credential,
        CancellationToken cancellationToken)
    {
        using var request = new HttpRequestMessage(
            HttpMethod.Post,
            "device/heartbeat"
        );

        request.Headers.Authorization =
            new AuthenticationHeaderValue("Bearer", credential.DeviceToken);

        using var response = await _http.SendAsync(request, cancellationToken);
        response.EnsureSuccessStatusCode();

        var result = await response.Content.ReadFromJsonAsync<HeartbeatResponse>(
            cancellationToken: cancellationToken
        );

        return result?.LastSeenAt;
    }

    public async Task<List<DeviceMessage>> GetMessagesAsync(
        DeviceCredential credential,
        CancellationToken cancellationToken)
    {
        using var request = new HttpRequestMessage(
            HttpMethod.Get,
            "device/messages"
        );

        request.Headers.Authorization =
            new AuthenticationHeaderValue("Bearer", credential.DeviceToken);

        using var response = await _http.SendAsync(request, cancellationToken);
        response.EnsureSuccessStatusCode();

        return await response.Content.ReadFromJsonAsync<List<DeviceMessage>>(
            cancellationToken: cancellationToken
        ) ?? new List<DeviceMessage>();
    }

    public async Task ConfirmDisplayedAsync(
        DeviceCredential credential,
        string messageId,
        CancellationToken cancellationToken)
    {
        if (!Guid.TryParse(messageId, out var parsedId))
            throw new ArgumentException(
                "Identifiant d'alerte invalide.",
                nameof(messageId)
            );

        using var request = new HttpRequestMessage(
            HttpMethod.Post,
            $"device/messages/{parsedId:D}/displayed"
        );

        request.Headers.Authorization =
            new AuthenticationHeaderValue("Bearer", credential.DeviceToken);

        using var response = await _http.SendAsync(request, cancellationToken);
        response.EnsureSuccessStatusCode();
    }

    public async Task ConfirmReceivedAsync(
        DeviceCredential credential,
        string messageId,
        CancellationToken cancellationToken)
    {
        if (!Guid.TryParse(messageId, out var parsedId))
            throw new ArgumentException("Identifiant d'alerte invalide.", nameof(messageId));

        using var request = new HttpRequestMessage(
            HttpMethod.Post,
            $"device/messages/{parsedId:D}/ack"
        );

        request.Headers.Authorization =
            new AuthenticationHeaderValue("Bearer", credential.DeviceToken);

        using var response = await _http.SendAsync(request, cancellationToken);
        response.EnsureSuccessStatusCode();
    }

    public void Dispose() => _http.Dispose();

    private sealed class EnrollmentRequest
    {
        [JsonPropertyName("enrollment_code")]
        public string EnrollmentCode { get; set; } = "";

        [JsonPropertyName("hostname")]
        public string Hostname { get; set; } = "";
    }

    private sealed class EnrollmentResponse
    {
        [JsonPropertyName("device_id")]
        public string DeviceId { get; set; } = "";

        [JsonPropertyName("hostname")]
        public string Hostname { get; set; } = "";

        [JsonPropertyName("device_token")]
        public string DeviceToken { get; set; } = "";
    }

    private sealed class HeartbeatResponse
    {
        [JsonPropertyName("status")]
        public string Status { get; set; } = "";

        [JsonPropertyName("last_seen_at")]
        public string? LastSeenAt { get; set; }
    }
}

public sealed class DeviceMessage
{
    [JsonPropertyName("id")]
    public string Id { get; set; } = "";

    [JsonPropertyName("title")]
    public string Title { get; set; } = "";

    [JsonPropertyName("body")]
    public string Body { get; set; } = "";

    [JsonPropertyName("priority")]
    public string Priority { get; set; } = "";

    [JsonPropertyName("published_at")]
    public DateTimeOffset? PublishedAt { get; set; }
}
