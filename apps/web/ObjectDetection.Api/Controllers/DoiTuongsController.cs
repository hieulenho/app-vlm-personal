using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using Minio.DataModel;
using ObjectDetection.Api.Data;
using ObjectDetection.Api.Models;
using ObjectDetection.Api.Services;
using ObjectDetection.Models.DTOs;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;

namespace ObjectDetection.Api.Controllers
{
    [Route("api/DoiTuong")]
    [ApiController]
    public class DoiTuongsController : ControllerBase
    {
        private readonly ObjectDetectContext _context;
        private readonly IMinioService _minioService;
        private readonly IConfiguration _configuration;

        private readonly ILogger<DoiTuongsController> _logger;

        public DoiTuongsController(ObjectDetectContext context, IMinioService minioService, IConfiguration configuration, ILogger<DoiTuongsController> logger)
        {
            _context = context;
            _minioService = minioService;
            _configuration = configuration;
            _logger = logger;
        }

        // GET: api/DoiTuongs
        [HttpGet]
        public async Task<ActionResult<IEnumerable<DoiTuongDto>>> GetAll()
        {
            var items = await _context.DoiTuongs.ToListAsync();
            var dtos = items.Select(x => MapToDto(x));
            return Ok(dtos);
        }

        // GET: api/DoiTuongs/5
        [HttpGet("{id}")]
        public async Task<ActionResult<DoiTuongDto>> GetById(int id)
        {
            var doiTuong = await _context.DoiTuongs.FindAsync(id);

            if (doiTuong == null)
            {
                return NotFound();
            }

            return Ok(MapToDto(doiTuong));
        }

        // POST: api/DoiTuongs
        [HttpPost]
        public async Task<ActionResult<DoiTuongDto>> Create([FromForm] CreateDoiTuongRequest request)
        {
            try 
            {
                string? imageUrl = null;
                var bucketName = _configuration["Minio:BucketName"] ?? "files";
                
                // Priority: File Upload (Multipart)
                if (request.ImageFile != null)
                {
                     imageUrl = await _minioService.UploadImageAsync(bucketName, request.ImageFile);
                }
                // Fallback: Base64 String
                else if (!string.IsNullOrEmpty(request.LinkAnhDaiDienMinio) && request.LinkAnhDaiDienMinio.StartsWith("data:image"))
                {
                     imageUrl = await _minioService.UploadBase64ImageAsync(bucketName, request.LinkAnhDaiDienMinio);
                     if (string.IsNullOrWhiteSpace(imageUrl))
                         return Problem("Không lưu được ảnh nhận dạng vào MinIO. Đối tượng chưa được lưu.", statusCode: 503);
                }
                else
                {
                    imageUrl = request.LinkAnhDaiDienMinio;
                }

                var entity = new DoiTuong
                {
                    TenDoiTuong = request.TenDoiTuong,
                    Nhan = request.Nhan,
                    MoTa = request.MoTa,
                    MauNhan = request.MauNhan,
                    LinkAnhDaiDienMinio = imageUrl
                };

                _context.DoiTuongs.Add(entity);
                await _context.SaveChangesAsync();

                return CreatedAtAction(nameof(GetById), new { id = entity.IdDoiTuong }, MapToDto(entity));
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, "Error creating DoiTuong");
                return StatusCode(500, ex.Message);
            }
        }

        // PUT: api/DoiTuongs/5
        [HttpPut("{id}")]
        public async Task<IActionResult> PutDoiTuong(int id, [FromForm] UpdateDoiTuongRequest request)
        {
            var entity = await _context.DoiTuongs.FindAsync(id);
            if (entity == null)
            {
                 return NotFound();
            }

            entity.TenDoiTuong = request.TenDoiTuong;
            entity.Nhan = request.Nhan;
            entity.MoTa = request.MoTa;
            entity.MauNhan = request.MauNhan;

            var bucketName = _configuration["Minio:BucketName"] ?? "files";

            // 1. Process New File Upload
            if (request.ImageFile != null)
            {
                 string? imageUrl = await _minioService.UploadImageAsync(bucketName, request.ImageFile);
                 if (imageUrl != null)
                 {
                     entity.LinkAnhDaiDienMinio = imageUrl;
                 }
            }
            // 2. Process Base64 (Fallback)
            else if (!string.IsNullOrEmpty(request.LinkAnhDaiDienMinio) && request.LinkAnhDaiDienMinio.StartsWith("data:image"))
            {
                 string? imageUrl = await _minioService.UploadBase64ImageAsync(bucketName, request.LinkAnhDaiDienMinio);
                 if (imageUrl != null) 
                 {
                     entity.LinkAnhDaiDienMinio = imageUrl;
                 }
            }
            // 3. Keep existing or string link
            else if (request.LinkAnhDaiDienMinio != null) 
            {
                 // Only update if it's explicitly sent (not null). 
                 // If client sends empty string, it might mean delete image? 
                 // For now, assume if String is passed, we take it.
                 entity.LinkAnhDaiDienMinio = request.LinkAnhDaiDienMinio;
            }
            
            _context.Entry(entity).State = EntityState.Modified;

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateConcurrencyException)
            {
                if (!DoiTuongExists(id))
                {
                    return NotFound();
                }
                else
                {
                    throw;
                }
            }

            return Ok(MapToDto(entity));
        }

        // DELETE: api/DoiTuongs/5
        [HttpDelete("{id}")]
        public async Task<IActionResult> DeleteDoiTuong(int id)
        {
            var doiTuong = await _context.DoiTuongs.FindAsync(id);
            if (doiTuong == null)
            {
                return NotFound();
            }

            _context.DoiTuongs.Remove(doiTuong);
            await _context.SaveChangesAsync();

            return NoContent();
        }

        // Add Paged Endpoint
        [HttpGet("paged")]
        public async Task<ActionResult<PagedResult<DoiTuongDto>>> GetPaged(int pageIndex = 1, int pageSize = 10, string? search = null)
        {
            var query = _context.DoiTuongs.AsQueryable();
            if (!string.IsNullOrWhiteSpace(search))
            {
                var term = search.Trim();
                query = query.Where(x => (x.TenDoiTuong != null && x.TenDoiTuong.Contains(term))
                    || (x.Nhan != null && x.Nhan.Contains(term)));
            }
            var totalCount = await query.CountAsync();
            var items = await query.OrderBy(x => x.IdDoiTuong).Skip((pageIndex - 1) * pageSize).Take(pageSize).ToListAsync();
            
            var dtos = items.Select(x => MapToDto(x)).ToList();

            return Ok(new PagedResult<DoiTuongDto>
            {
                Items = dtos,
                TotalCount = totalCount,
                PageIndex = pageIndex,
                PageSize = pageSize
            });
        }

        // Proxy Endpoint to avoid Mixed Content (HTTPS -> HTTP)
        [HttpGet("image/files/{*fileName}")]
        public async Task<IActionResult> GetImage(string fileName)
        {
            try
            {
                // Decode filename in case it was double-encoded or contains special chars
                var decodedFileName = System.Net.WebUtility.UrlDecode(fileName);
                
                var bucketName = _configuration["Minio:BucketName"] ?? "files";
                _logger.LogInformation($"Proxying image for bucket: {bucketName}, file: {decodedFileName}");
                
                var (stream, contentType) = await _minioService.GetFileStreamAsync(bucketName, decodedFileName);
                return File(stream, contentType ?? "application/octet-stream");
            }
            catch (Exception ex)
            {
                _logger.LogError(ex, $"Failed to get image {fileName}. Serving placeholder.");

                var placeholderUrl = "https://th.bing.com/th/id/R.c0ad9b74f9938e76872b8df39bad8bc1?rik=KA6XyWb1jAM2ig&riu=http%3a%2f%2fmedia.vietq.vn%2ffiles%2fhe-thong-phong-khong-pantsir-s1-nga-2.jpg&ehk=F8eaRGXCtvi2D3KywNOHyuqQVJF6uCSyKcBbhRQDQ2A%3d&risl=&pid=ImgRaw&r=0";
                
                return Redirect(placeholderUrl);
            }
        }

        private bool DoiTuongExists(int id)
        {
            return _context.DoiTuongs.Any(e => e.IdDoiTuong == id);
        }

        private DoiTuongDto MapToDto(DoiTuong entity)
        {
            var dto = new DoiTuongDto
            {
                IdDoiTuong = entity.IdDoiTuong,
                TenDoiTuong = entity.TenDoiTuong,
                Nhan = entity.Nhan,
                MoTa = entity.MoTa,
                MauNhan = entity.MauNhan,
                LinkAnhDaiDienMinio = entity.LinkAnhDaiDienMinio
            };

            // URL Rewriting to use Proxy (Fix Mixed Content: Client HTTPS -> API HTTPS -> MinIO HTTP)
            if (!string.IsNullOrEmpty(dto.LinkAnhDaiDienMinio))
            {
                var minioConfig = _configuration.GetSection("Minio");
                var endpoint = minioConfig["Endpoint"];
                var publicUrl = minioConfig["PublicUrl"];

                // 1. Handle Relative Path (New Standard: /bucket/file)
                if (dto.LinkAnhDaiDienMinio.StartsWith("/"))
                {
                    // Extract filename from /bucket/filename
                    var lastSlash = dto.LinkAnhDaiDienMinio.LastIndexOf('/');
                    if (lastSlash >= 0)
                    {
                        var fileName = dto.LinkAnhDaiDienMinio.Substring(lastSlash + 1);
                        var baseUrl = $"{Request.Scheme}://{Request.Host}";
                        // Construct Proxy Link: https://api-host/api/DoiTuong/image/files/{fileName}
                        dto.LinkAnhDaiDienMinio = $"{baseUrl}/api/DoiTuong/image/files/{fileName}";
                    }
                }
                // 2. Handle Absolute Path (Legacy Data: http://minio:9000/bucket/file)
                else
                {
                    bool useProxy = true;
                    if (!string.IsNullOrEmpty(publicUrl) && publicUrl.StartsWith("https://", StringComparison.OrdinalIgnoreCase))
                    {
                        useProxy = false;
                    }

                    if (useProxy)
                    {
                        bool isInternalLink = (!string.IsNullOrEmpty(endpoint) && dto.LinkAnhDaiDienMinio.Contains(endpoint))
                                           || (!string.IsNullOrEmpty(publicUrl) && dto.LinkAnhDaiDienMinio.Contains(publicUrl));

                        if (isInternalLink)
                        {
                            try 
                            {
                                var uri = new Uri(dto.LinkAnhDaiDienMinio);
                                var segments = uri.Segments; // /, files/, filename
                                if (segments.Length >= 1)
                                {
                                        var fileName = segments[segments.Length - 1];
                                        var baseUrl = $"{Request.Scheme}://{Request.Host}";
                                        dto.LinkAnhDaiDienMinio = $"{baseUrl}/api/DoiTuong/image/files/{fileName}";
                                }
                            }
                            catch
                            {
                                // Ignore parsing errors
                            }
                        }
                    }
                }
            }

            return dto;
        }
    }
}
