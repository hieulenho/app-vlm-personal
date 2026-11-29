using System;
using System.Collections.Generic;

namespace ObjectDetection.Api.Models;

public partial class DoiTuongAnh
{
    public int IdAnh { get; set; }

    public int IdDoiTuong { get; set; }

    public string? Nhan { get; set; }

    public string? LinkAnhMinio { get; set; }

    public virtual Anh IdAnhNavigation { get; set; } = null!;

    public virtual DoiTuong IdDoiTuongNavigation { get; set; } = null!;
}
