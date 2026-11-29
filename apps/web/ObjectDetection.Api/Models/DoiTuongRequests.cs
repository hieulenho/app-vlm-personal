using Microsoft.AspNetCore.Http;

namespace ObjectDetection.Api.Models
{
    public class CreateDoiTuongRequest
    {
        public string? TenDoiTuong { get; set; }
        public string? Nhan { get; set; }
        public string? MoTa { get; set; }
        public string? MauNhan { get; set; }
        public string? LinkAnhDaiDienMinio { get; set; } // For backward compatibility or text link
        public IFormFile? ImageFile { get; set; }
    }

    public class UpdateDoiTuongRequest
    {
        public string? TenDoiTuong { get; set; }
        public string? Nhan { get; set; }
        public string? MoTa { get; set; }
        public string? MauNhan { get; set; }
        public string? LinkAnhDaiDienMinio { get; set; }
        public IFormFile? ImageFile { get; set; }
    }
}
