using Microsoft.Extensions.Configuration;
using Xunit;

namespace Forge.Chat.Tests;

public class ChatSettingsTests
{
    [Fact]
    public void Load_UsesDefaultPortsWhenNothingIsConfigured()
    {
        var emptyConfiguration = new ConfigurationBuilder().Build();

        var settings = ChatSettings.Load(emptyConfiguration);

        Assert.Equal(5050, settings.HttpPort);
        Assert.Equal(50053, settings.GrpcPort);
    }
}
