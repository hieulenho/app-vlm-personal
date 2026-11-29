using System;
using System.Collections.Generic;

namespace ObjectDetection.Api.Models;

public partial class PhienNhanDangNhatKy
{
    public int IdNhatKyPhien { get; set; }

    public int? IdPhienNhanDang { get; set; }

    public string? ThoiGianBatDau { get; set; }

    public string? ThoiGianKetThuc { get; set; }

    public virtual PhienNhanDang? IdPhienNhanDangNavigation { get; set; }

    public virtual ICollection<KetQuaNhanDang> KetQuaNhanDangs { get; set; } = new List<KetQuaNhanDang>();

    public virtual ICollection<KhoangThoiGianPhatHien> KhoangThoiGianPhatHiens { get; set; } = new List<KhoangThoiGianPhatHien>();

    public virtual ICollection<VideoLuuLai> VideoLuuLais { get; set; } = new List<VideoLuuLai>();
}
