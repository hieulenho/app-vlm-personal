using System;
using System.Collections.Generic;

namespace ObjectDetection.Api.Models;

public partial class DoiTuong
{
    public int IdDoiTuong { get; set; }

    public string? TenDoiTuong { get; set; }

    public string? Nhan { get; set; }

    public string? MoTa { get; set; }

    public string? MauNhan { get; set; }

    public string? LinkAnhDaiDienMinio { get; set; }

    public virtual ICollection<DoiTuongAnh> DoiTuongAnhs { get; set; } = new List<DoiTuongAnh>();

    public virtual ICollection<DoiTuongVideo> DoiTuongVideos { get; set; } = new List<DoiTuongVideo>();

    public virtual ICollection<KetQuaNhanDang> KetQuaNhanDangs { get; set; } = new List<KetQuaNhanDang>();
}
