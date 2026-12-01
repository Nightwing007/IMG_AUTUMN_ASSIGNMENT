using Microsoft.Extensions.Diagnostics.HealthChecks;
using Forge.Chat;
using Forge.Chat.Api;
using Microsoft.AspNetCore.Server.Kestrel.Core;

var builder = WebApplication.CreateBuilder(args);
var settings = ChatSettings.Load(builder.Configuration);

builder.WebHost.ConfigureKestrel(kestrel =>
{
    kestrel.ListenAnyIP(settings.HttpPort, listen => listen.Protocols = HttpProtocols.Http1);
    kestrel.ListenAnyIP(settings.GrpcPort, listen => listen.Protocols = HttpProtocols.Http2);
});

builder.Services.AddSignalR();
builder.Services.AddGrpc();
builder.Services.AddGrpcHealthChecks().AddCheck("self", () => HealthCheckResult.Healthy());

var app = builder.Build();

app.MapHub<ChatHub>("/hubs/chat");
app.MapGrpcHealthChecksService();
app.MapGet("/health", () => Results.Ok(new { status = "ok" }));

app.Lifetime.ApplicationStarted.Register(() =>
{
    app.Logger.LogInformation("listening on {Port} (http)", settings.HttpPort);
    app.Logger.LogInformation("listening on {Port} (grpc)", settings.GrpcPort);
});

app.Run();
