using System;
using System.Collections.Generic;

namespace ObjectDetection.Api.Models;

public partial class KetQuaNhanDang
{
    public int IdKetQuaNhanDang { get; set; }

    public int? IdNhatKyPhien { get; set; }

    public int? IdDoiTuong { get; set; }

    public string? Frame { get; set; }

    public string? ViTriX { get; set; }

    public string? ViTriY { get; set; }

    public string? KichThuocX { get; set; }

    public string? KichThuocY { get; set; }

    public virtual DoiTuong? IdDoiTuongNavigation { get; set; }

    public virtual PhienNhanDangNhatKy? IdNhatKyPhienNavigation { get; set; }
}
