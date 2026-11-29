using System;
using System.Collections.Generic;

namespace ObjectDetection.Api.Models;

public partial class Anh
{
    public int IdAnh { get; set; }

    public string? DuLieuAnh { get; set; }

    public virtual ICollection<DoiTuongAnh> DoiTuongAnhs { get; set; } = new List<DoiTuongAnh>();
}
