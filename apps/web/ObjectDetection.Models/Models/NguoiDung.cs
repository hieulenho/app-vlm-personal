using System;
using System.Collections.Generic;

namespace ObjectDetection.Api.Models;

public partial class NguoiDung
{
    public string IdNguoiDung { get; set; } = null!;

    public string? TenNguoidung { get; set; }

    public string? MatKhauHash { get; set; }

    public string? Email { get; set; }

    public virtual ICollection<PhienNhanDang> PhienNhanDangs { get; set; } = new List<PhienNhanDang>();
}
