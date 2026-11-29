using System;
using System.Collections.Generic;

namespace ObjectDetection.Api.Models;

public partial class NguonDuLieu
{
    public int IdNguonDuLieu { get; set; }

    public string? TenNguonDuLieu { get; set; }

    public string? MoTa { get; set; }

    public string? Config { get; set; }

    public virtual ICollection<VideoLuuLai> VideoLuuLais { get; set; } = new List<VideoLuuLai>();
}
