using System;
using System.Collections.Generic;

namespace ObjectDetection.Api.Models;

public partial class KhoangThoiGianPhatHien
{
    public int IdKhoangThoiGian { get; set; }

    public int? IdNhatKyPhien { get; set; }

    public string? FrameBatDau { get; set; }

    public string? FrameKetThuc { get; set; }

    public string? MauSac { get; set; }

    public virtual PhienNhanDangNhatKy? IdNhatKyPhienNavigation { get; set; }
}
