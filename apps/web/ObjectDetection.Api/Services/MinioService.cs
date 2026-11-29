using Microsoft.Extensions.Configuration;
using Minio;
using Minio.DataModel.Args;
using System;
using System.Collections.Concurrent;
using System.IO;
using System.Threading.Tasks;

namespace ObjectDetection.Api.Services
{
    public class MinioService : IMinioService
    {
        private readonly IMinioClient _minioClient;
        private readonly IConfiguration _configuration;
        // Cache to store known existing buckets to avoid repeated checks
        private static readonly ConcurrentDictionary<string, bool> _bucketCache = new ConcurrentDictionary<string, bool>();

        public MinioService(IConfiguration configuration)
        {
            _configuration = configuration;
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

        public async Task<string?> UploadBase64ImageAsync(string bucketName, string? base64Image)
        {
            if (string.IsNullOrEmpty(base64Image) || !base64Image.StartsWith("data:image"))
            {
                return null;
            }

            try
            {
                // Format: data:image/png;base64,.....
                var parts = base64Image.Split(',');
                var header = parts[0];
                var base64Data = parts[1];

                // Get extension from header
                var extension = header.Split(';')[0].Split('/')[1];
                var contentType = header.Split(';')[0].Split(':')[1];

                var bytes = Convert.FromBase64String(base64Data);
                var fileName = $"{Guid.NewGuid()}.{extension}";

                using (var stream = new MemoryStream(bytes))
                {
                    return await UploadFileAsync(bucketName, fileName, stream, contentType);
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Image Processing Error: {ex.Message}");
                return null;
            }
        }

        public async Task<string> UploadFileAsync(string bucketName, string fileName, Stream stream, string contentType)
        {
            try
            {
                if (!_bucketCache.ContainsKey(bucketName))
                {
                    bool found = await _minioClient.BucketExistsAsync(new BucketExistsArgs().WithBucket(bucketName));
                    if (!found)
                    {
                        await _minioClient.MakeBucketAsync(new MakeBucketArgs().WithBucket(bucketName));
                    }
                    
                    // Enforce Public Policy even if bucket existed (fixes cases where policy was missing)
                    // This runs only once per app restart per bucket.
                    var policyJson = $@"{{
                        ""Version"": ""2012-10-17"",
                        ""Statement"": [
                            {{
                                ""Effect"": ""Allow"",
                                ""Principal"": {{
                                    ""AWS"": [
                                        ""*""
                                    ]
                                }},
                                ""Action"": [
                                    ""s3:GetObject""
                                ],
                                ""Resource"": [
                                    ""arn:aws:s3:::{bucketName}/*""
                                ]
                            }}
                        ]
                    }}";
                    
                    try 
                    {
                         await _minioClient.SetPolicyAsync(new SetPolicyArgs().WithBucket(bucketName).WithPolicy(policyJson));
                    }
                    catch (Exception policyEx)
                    {
                        // Log but continue if policy setting fails (e.g. insufficient permissions), 
                        // though this might mean images remain private.
                         Console.WriteLine($"Warning: Failed to set policy for bucket {bucketName}: {policyEx.Message}");
                    }
                    
                    _bucketCache.TryAdd(bucketName, true);
                }

                // Ensure stream is at the beginning
                if (stream.CanSeek && stream.Position != 0)
                {
                    stream.Position = 0;
                }

                var putObjectArgs = new PutObjectArgs()
                    .WithBucket(bucketName)
                    .WithObject(fileName)
                    .WithStreamData(stream)
                    .WithObjectSize(stream.Length)
                    .WithContentType(contentType);

                await _minioClient.PutObjectAsync(putObjectArgs);

                // Construct Return URL using Configuration
                // Modified per user request: Return relative path /{bucketName}/{fileName}
                // This makes the database independent of the Minio Server IP/Domain changes.
                return $"/{bucketName}/{fileName}";
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Minio Upload Error: {ex.Message}");
                throw;
            }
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
            catch (Exception ex)
            {
                 Console.WriteLine($"MinIO Get File Error: {ex.Message}");
                 throw;
            }
        }
        public async Task<string?> UploadImageAsync(string bucketName, IFormFile? file)
        {
            if (file == null || file.Length == 0)
            {
                return null;
            }

            try
            {
                var extension = Path.GetExtension(file.FileName).TrimStart('.');
                if (string.IsNullOrEmpty(extension)) extension = "png"; // fallback

                var fileName = $"{Guid.NewGuid()}.{extension}";
                var contentType = file.ContentType;

                using (var stream = file.OpenReadStream())
                {
                    return await UploadFileAsync(bucketName, fileName, stream, contentType);
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Image Processing Error: {ex.Message}");
                return null;
            }
        }
    }
}
