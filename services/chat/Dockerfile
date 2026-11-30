FROM mcr.microsoft.com/dotnet/sdk:8.0 AS build
WORKDIR /repo
COPY contracts contracts
COPY services/chat services/chat
RUN dotnet publish services/chat/src/Forge.Chat -c Release -o /out

FROM mcr.microsoft.com/dotnet/aspnet:8.0
WORKDIR /app
COPY --from=build /out .
EXPOSE 5050 50053
ENTRYPOINT ["dotnet", "Forge.Chat.dll"]
