using System;
using System.Collections.Generic;

namespace ObjectDetection.Api.Models;

public partial class Video
{
    public int IdVideo { get; set; }

    public string? DuLieuVideo { get; set; }

    public virtual ICollection<DoiTuongVideo> DoiTuongVideos { get; set; } = new List<DoiTuongVideo>();
}
