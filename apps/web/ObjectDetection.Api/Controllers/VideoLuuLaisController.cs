using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using ObjectDetection.Api.Data;
using ObjectDetection.Api.Models;

namespace ObjectDetection.Api.Controllers
{
    [Route("api/[controller]")]
    [ApiController]
    public class VideoLuuLaisController : ControllerBase
    {
        private readonly ObjectDetectContext _context;

        public VideoLuuLaisController(ObjectDetectContext context)
        {
            _context = context;
        }

        // GET: api/VideoLuuLais
        [HttpGet]
        public async Task<ActionResult<IEnumerable<VideoLuuLai>>> GetVideoLuuLais()
        {
            return await _context.VideoLuuLais.ToListAsync();
        }

        // GET: api/VideoLuuLais/5
        [HttpGet("{id}")]
        public async Task<ActionResult<VideoLuuLai>> GetVideoLuuLai(int id)
        {
            var videoLuuLai = await _context.VideoLuuLais.FindAsync(id);

            if (videoLuuLai == null)
            {
                return NotFound();
            }

            return videoLuuLai;
        }

        // PUT: api/VideoLuuLais/5
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPut("{id}")]
        public async Task<IActionResult> PutVideoLuuLai(int id, VideoLuuLai videoLuuLai)
        {
            if (id != videoLuuLai.IdVideoLuuLai)
            {
                return BadRequest();
            }

            _context.Entry(videoLuuLai).State = EntityState.Modified;

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateConcurrencyException)
            {
                if (!VideoLuuLaiExists(id))
                {
                    return NotFound();
                }
                else
                {
                    throw;
                }
            }

            return NoContent();
        }

        // POST: api/VideoLuuLais
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPost]
        public async Task<ActionResult<VideoLuuLai>> PostVideoLuuLai(VideoLuuLai videoLuuLai)
        {
            _context.VideoLuuLais.Add(videoLuuLai);
            await _context.SaveChangesAsync();

            return CreatedAtAction("GetVideoLuuLai", new { id = videoLuuLai.IdVideoLuuLai }, videoLuuLai);
        }

        // DELETE: api/VideoLuuLais/5
        [HttpDelete("{id}")]
        public async Task<IActionResult> DeleteVideoLuuLai(int id)
        {
            var videoLuuLai = await _context.VideoLuuLais.FindAsync(id);
            if (videoLuuLai == null)
            {
                return NotFound();
            }

            _context.VideoLuuLais.Remove(videoLuuLai);
            await _context.SaveChangesAsync();

            return NoContent();
        }

        private bool VideoLuuLaiExists(int id)
        {
            return _context.VideoLuuLais.Any(e => e.IdVideoLuuLai == id);
        }
    }
}
