using Microsoft.Extensions.Configuration;
using Minio;
using Minio.DataModel.Args;
using System;
using Minio.Exceptions;
using System.IO;
using System.Threading.Tasks;

namespace ObjectDetection.Api.Services
{
    public class MinioService : IMinioService
    {
        private readonly IMinioClient _minioClient;

        public MinioService(IConfiguration configuration)
        {
            var minioConfig = configuration.GetSection("Minio");
            
            var endpoint = minioConfig["Endpoint"];
            var accessKey = minioConfig["AccessKey"];
            var secretKey = minioConfig["SecretKey"];
            // Default to false if not specified
            var useSSL = minioConfig.GetValue<bool>("UseSSL");

            _minioClient = new MinioClient()
                .WithEndpoint(endpoint)
                .WithCredentials(accessKey, secretKey)
                .WithSSL(useSSL)
                .Build();
        }

        public async Task CheckConnectionAsync(string bucketName, CancellationToken cancellationToken)
        {
            // A missing bucket is normal before the first upload on a fresh volume.
            await _minioClient.BucketExistsAsync(new BucketExistsArgs().WithBucket(bucketName), cancellationToken);
        }

        public async Task<string?> UploadBase64ImageAsync(string bucketName, string? base64Image)
        {
            if (string.IsNullOrEmpty(base64Image)) return null;

            var comma = base64Image.IndexOf(',');
            if (comma < 0) throw new FormatException("Invalid image data URL");
            var header = base64Image[..comma];
            if (!header.StartsWith("data:image/", StringComparison.OrdinalIgnoreCase)
                || !header.EndsWith(";base64", StringComparison.OrdinalIgnoreCase))
                throw new FormatException("Invalid image data URL");

            var contentType = header[5..^7];
            var bytes = Convert.FromBase64String(base64Image[(comma + 1)..]);
            if (bytes.Length == 0) throw new FormatException("Image is empty");

            using var stream = new MemoryStream(bytes);
            return await UploadFileAsync(bucketName, NewFileName(contentType), stream, contentType);
        }

        public async Task<string> UploadFileAsync(string bucketName, string fileName, Stream stream, string contentType)
        {
            if (!await _minioClient.BucketExistsAsync(new BucketExistsArgs().WithBucket(bucketName)))
            {
                try
                {
                    await _minioClient.MakeBucketAsync(new MakeBucketArgs().WithBucket(bucketName));
                }
                catch (MinioException)
                {
                    // Two uploads can race to initialize the first bucket.
                    if (!await _minioClient.BucketExistsAsync(new BucketExistsArgs().WithBucket(bucketName))) throw;
                }
            }

            var args = new PutObjectArgs()
                .WithBucket(bucketName)
                .WithObject(fileName)
                .WithStreamData(stream)
                .WithObjectSize(stream.Length)
                .WithContentType(contentType);
            await _minioClient.PutObjectAsync(args);

            // Keep only the bucket/object key in MySQL. The HTTP host is not durable.
            return $"/{bucketName}/{fileName}";
        }

        private static string NewFileName(string contentType)
        {
            var extension = contentType.ToLowerInvariant() switch
            {
                "image/jpeg" => ".jpg",
                "image/png" => ".png",
                "image/gif" => ".gif",
                "image/webp" => ".webp",
                "image/bmp" => ".bmp",
                _ => ""
            };
            return $"{Guid.NewGuid()}{extension}";
        }

        public async Task<(Stream Stream, string ContentType)> GetFileStreamAsync(string bucketName, string fileName)
        {
            var memoryStream = new MemoryStream();
            string contentType = "application/octet-stream";

            try
            {
                // Try to get object stats for content type, but don't block download if it fails (e.g. permission issues on HeadObject)
                try 
                {
                    var statArgs = new StatObjectArgs()
                        .WithBucket(bucketName)
                        .WithObject(fileName);
                    var stat = await _minioClient.StatObjectAsync(statArgs);
                    contentType = stat.ContentType;
                }
                catch (Exception statEx)
                {
                    Console.WriteLine($"Warning: Could not stat object {fileName}: {statEx.Message}. Proceeding with download.");
                }

                // Get object
                var args = new GetObjectArgs()
                    .WithBucket(bucketName)
                    .WithObject(fileName)
                    .WithCallbackStream((stream) =>
                    {
                        stream.CopyTo(memoryStream);
                    });
                
                await _minioClient.GetObjectAsync(args);
                memoryStream.Position = 0;
                
                return (memoryStream, contentType);
            }
            catch
            {
                memoryStream.Dispose();
                throw;
            }
        }

        public async Task<string?> UploadImageAsync(string bucketName, IFormFile? file)
        {
            if (file == null) return null;
            if (file.Length == 0) throw new FormatException("Image is empty");

            using var stream = file.OpenReadStream();
            return await UploadFileAsync(bucketName, NewFileName(file.ContentType), stream, file.ContentType);
        }
    }
}
