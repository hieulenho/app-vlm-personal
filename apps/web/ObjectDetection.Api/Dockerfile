FROM mcr.microsoft.com/dotnet/sdk:9.0 AS build
WORKDIR /src
COPY ["ObjectDetection.Api/ObjectDetection.Api.csproj", "ObjectDetection.Api/"]
COPY ["ObjectDetection.Models/ObjectDetection.Models.csproj", "ObjectDetection.Models/"]
RUN dotnet restore "ObjectDetection.Api/ObjectDetection.Api.csproj"
COPY . .
WORKDIR "/src/ObjectDetection.Api"
RUN dotnet publish "ObjectDetection.Api.csproj" -c Release -o /app/publish

FROM mcr.microsoft.com/dotnet/aspnet:9.0
WORKDIR /app
COPY --from=build /app/publish .
EXPOSE 8080
ENTRYPOINT ["dotnet", "ObjectDetection.Api.dll"]
