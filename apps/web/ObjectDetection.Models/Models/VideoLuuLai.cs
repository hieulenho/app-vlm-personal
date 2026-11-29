using System;
using System.Collections.Generic;

namespace ObjectDetection.Api.Models;

public partial class VideoLuuLai
{
    public int IdVideoLuuLai { get; set; }

    public int? IdNhatKyPhien { get; set; }

    public int? IdNguonDuLieu { get; set; }

    public string? DoDai { get; set; }

    public string? DoPhanGiai { get; set; }

    public string? LinkVideoMinio { get; set; }

    public virtual NguonDuLieu? IdNguonDuLieuNavigation { get; set; }

    public virtual PhienNhanDangNhatKy? IdNhatKyPhienNavigation { get; set; }
}
