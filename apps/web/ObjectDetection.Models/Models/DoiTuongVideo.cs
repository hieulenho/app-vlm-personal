using System;
using System.Collections.Generic;

namespace ObjectDetection.Api.Models;

public partial class DoiTuongVideo
{
    public int IdVideo { get; set; }

    public int IdDoiTuong { get; set; }

    public string? Nhan { get; set; }

    public string? LinkVideoMinio { get; set; }

    public virtual DoiTuong IdDoiTuongNavigation { get; set; } = null!;

    public virtual Video IdVideoNavigation { get; set; } = null!;
}
