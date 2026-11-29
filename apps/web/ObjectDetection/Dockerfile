# Stage 1: Build Blazor WebAssembly Frontend
FROM mcr.microsoft.com/dotnet/sdk:9.0 AS build
WORKDIR /src
COPY ["ObjectDetection/ObjectDetection.csproj", "ObjectDetection/"]
COPY ["ObjectDetection.Models/ObjectDetection.Models.csproj", "ObjectDetection.Models/"]
RUN dotnet restore "ObjectDetection/ObjectDetection.csproj"

COPY ["ObjectDetection/", "ObjectDetection/"]
COPY ["ObjectDetection.Models/", "ObjectDetection.Models/"]
WORKDIR "/src/ObjectDetection"
RUN dotnet publish "ObjectDetection.csproj" -c Release -o /app/publish /p:RunAOTCompilation=false

# Stage 2: Lightweight Nginx Frontend Container
FROM nginx:alpine
COPY --from=build /app/publish/wwwroot /usr/share/nginx/html
COPY ["ObjectDetection/nginx.conf", "/etc/nginx/conf.d/default.conf"]

RUN cat <<'EOF' > /docker-entrypoint.d/40-configure-blazor.sh
#!/bin/sh
set -eu
escape_json() {
  printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g'
}
BACKEND_URL="$(escape_json "${BACKEND_API_URL:-same-origin}")"
DOTNET_URL="$(escape_json "${DOTNET_API_URL:-/dotnet-api/}")"
cat > /usr/share/nginx/html/appsettings.json <<JSON
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft.AspNetCore": "Warning"
    }
  },
  "AllowedHosts": "*",
  "BackendApiUrl": "${BACKEND_URL}",
  "DotNetApiUrl": "${DOTNET_URL}",
  "DateTimeFormat": "dd/MM/yyyy hh:mm",
  "DateOnlyFormat": "dd/MM/yyyy"
}
JSON
EOF
RUN chmod +x /docker-entrypoint.d/40-configure-blazor.sh

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
