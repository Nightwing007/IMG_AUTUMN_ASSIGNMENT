namespace Forge.Chat;

public class ChatSettings
{
    public int HttpPort { get; init; } = 5050;
    public int GrpcPort { get; init; } = 50053;
    public string DatabaseConnection { get; init; } = "Host=localhost;Port=5434;Database=chat;Username=chat;Password=chat";
    public string RabbitMqUrl { get; init; } = "amqp://forge:forge@localhost:5672";
    public string IdentityGrpcAddress { get; init; } = "http://localhost:50051";

    public static ChatSettings Load(IConfiguration configuration)
    {
        return configuration.GetSection("Chat").Get<ChatSettings>() ?? new ChatSettings();
    }
}
