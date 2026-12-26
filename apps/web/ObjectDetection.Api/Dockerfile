FROM mcr.microsoft.com/dotnet/sdk:9.0 AS build
WORKDIR /src
COPY ["ObjectDetection.Api/ObjectDetection.Api.csproj", "ObjectDetection.Api/"]
COPY ["ObjectDetection.Models/ObjectDetection.Models.csproj", "ObjectDetection.Models/"]
RUN dotnet restore "ObjectDetection.Api/ObjectDetection.Api.csproj"
COPY ["ObjectDetection.Api/", "ObjectDetection.Api/"]
COPY ["ObjectDetection.Models/", "ObjectDetection.Models/"]
WORKDIR /src/ObjectDetection.Api
RUN dotnet publish "ObjectDetection.Api.csproj" -c Release -o /app/publish --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:9.0 AS runtime
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
ENV ASPNETCORE_URLS=http://+:8080 \
    DISABLE_HTTPS_REDIRECT=true
COPY --from=build /app/publish .
EXPOSE 8080
ENTRYPOINT ["dotnet", "ObjectDetection.Api.dll"]
