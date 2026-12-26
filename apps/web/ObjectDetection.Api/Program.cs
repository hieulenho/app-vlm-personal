using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using Microsoft.IdentityModel.Tokens;
using System.Text;
using ObjectDetection.Api;
using ObjectDetection.Api.Data;
//using ObjectDetection.Api.Entities;
using ObjectDetection.Api.Extensions;
using ObjectDetection.Api.Models;
using ObjectDetection.Api.Services;
//using ObjectDetection.Api.Repositories;
//using ObjectDetection.Api.Controllers;

var builder = WebApplication.CreateBuilder(args);

var Configuration = builder.Configuration;
// Add services to the container.


builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(options =>
    {
        options.TokenValidationParameters = new TokenValidationParameters
        {
            ValidateIssuer = true,
            ValidateAudience = true,
            ValidateLifetime = true,
            ValidateIssuerSigningKey = true,
            ValidIssuer = Configuration["JwtIssuer"],
            ValidAudience = Configuration["JwtAudience"],
            IssuerSigningKey = Configuration["JwtSecurityKey"] is { Length: > 0 } key
                ? new SymmetricSecurityKey(Encoding.UTF8.GetBytes(key))
                : null
        };
    });

builder.Services.AddControllers();
// Learn more about configuring Swagger/OpenAPI at https://aka.ms/aspnetcore/swashbuckle
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();


var connectionString = builder.Configuration.GetConnectionString("DefaultConnection");
if (!string.IsNullOrWhiteSpace(connectionString))
{
    var serverVersion = builder.Configuration["LocalPersistence:MySqlVersion"] is { Length: > 0 } version
        ? new MySqlServerVersion(Version.Parse(version))
        : ServerVersion.AutoDetect(connectionString);
    builder.Services.AddDbContext<ObjectDetectContext>(options => options.UseMySql(connectionString, serverVersion));
}
else
{
    builder.Logging.AddFilter("ObjectDetection.Api", LogLevel.Warning);
}

builder.Services.AddScoped<IMinioService, MinioService>();


builder.Services.AddCors(options =>
{
    options.AddPolicy("CorsPolicy",
        builder => builder
        .AllowAnyOrigin()
        .AllowAnyMethod()
        .AllowAnyHeader());
});


var app = builder.Build();

// Local app-vlm development can provision an empty schema without dropping data.
// Production deployments opt in to their own migration strategy instead.
if (builder.Configuration.GetValue<bool>("LocalPersistence:EnsureCreated"))
{
    using var dbScope = app.Services.CreateScope();
    var db = dbScope.ServiceProvider.GetRequiredService<ObjectDetectContext>();
    await db.Database.EnsureCreatedAsync();
}

//app.MigrateDbContext<ObjectDetectionDbContext>((context, services) =>
//{
//    var logger = services.GetRequiredService<ILogger<ObjectDetectionDbContextSeed>>();
//    new ObjectDetectionDbContextSeed().SeedAsync(context, logger).Wait();
//});

// Configure the HTTP request pipeline.
if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

if (!string.Equals(Environment.GetEnvironmentVariable("DISABLE_HTTPS_REDIRECT"), "true", StringComparison.OrdinalIgnoreCase))
{
    app.UseHttpsRedirection();
}

app.UseRouting();

app.UseCors("CorsPolicy");

app.UseAuthentication();

app.UseAuthorization();

app.MapControllers();

app.MapGet("/health/ready", async (HttpContext http, ILogger<Program> logger) =>
{
    try
    {
        var db = http.RequestServices.GetRequiredService<ObjectDetectContext>();
        await db.DoiTuongs.AsNoTracking().Select(item => item.IdDoiTuong)
            .FirstOrDefaultAsync(http.RequestAborted);
        var minio = http.RequestServices.GetRequiredService<IMinioService>();
        await minio.CheckConnectionAsync(Configuration["Minio:BucketName"] ?? "files", http.RequestAborted);
        return Results.Ok(new { status = "ready" });
    }
    catch (Exception ex) when (!http.RequestAborted.IsCancellationRequested)
    {
        logger.LogWarning(ex, "Object storage or database is not ready");
        return Results.StatusCode(StatusCodes.Status503ServiceUnavailable);
    }
});


app.Run();

//var host = CreateHostBuilder(args).Build();
//host.Run();


//IHostBuilder CreateHostBuilder(string[] args)
//{
//    return Host.CreateDefaultBuilder(args)
//        .ConfigureWebHostDefaults(webBuilder =>
//        {
//            webBuilder.UseStartup<Startup>();
//        });
//}
