namespace ObjectDetection.Models.DTOs
{
    public class DoiTuongDto
    {
        public int IdDoiTuong { get; set; }
        public string? TenDoiTuong { get; set; }
        public string? Nhan { get; set; }
        public string? MoTa { get; set; }
        public string? MauNhan { get; set; }
        public string? LinkAnhDaiDienMinio { get; set; }
    }

    public class CreateDoiTuongDto
    {
        public string? TenDoiTuong { get; set; }
        public string? Nhan { get; set; }
        public string? MoTa { get; set; }
        public string? MauNhan { get; set; }
        public string? LinkAnhDaiDienMinio { get; set; }
    }

    public class UpdateDoiTuongDto
    {
        public string? TenDoiTuong { get; set; }
        public string? Nhan { get; set; }
        public string? MoTa { get; set; }
        public string? MauNhan { get; set; }
        public string? LinkAnhDaiDienMinio { get; set; }
    }
}
