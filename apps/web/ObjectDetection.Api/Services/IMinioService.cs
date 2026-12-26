namespace ObjectDetection.Api.Services
{
    public interface IMinioService
    {
        Task CheckConnectionAsync(string bucketName, CancellationToken cancellationToken);
        Task<(Stream Stream, string ContentType)> GetFileStreamAsync(string bucketName, string fileName);
        Task<string> UploadFileAsync(string bucketName, string fileName, Stream stream, string contentType);
        Task<string?> UploadBase64ImageAsync(string bucketName, string? base64Image);
        Task<string?> UploadImageAsync(string bucketName, Microsoft.AspNetCore.Http.IFormFile? file);
    }
}
