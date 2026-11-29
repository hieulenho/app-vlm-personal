using System;
using System.Collections.Generic;

namespace ObjectDetection.Api.Models;

public partial class PhienNhanDang
{
    public int IdPhienNhanDang { get; set; }

    public string? IdNguoiDung { get; set; }

    public virtual NguoiDung? IdNguoiDungNavigation { get; set; }

    public virtual ICollection<PhienNhanDangNhatKy> PhienNhanDangNhatKies { get; set; } = new List<PhienNhanDangNhatKy>();
}
