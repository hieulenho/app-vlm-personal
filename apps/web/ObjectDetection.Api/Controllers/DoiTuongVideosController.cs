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
    public class DoiTuongVideosController : ControllerBase
    {
        private readonly ObjectDetectContext _context;

        public DoiTuongVideosController(ObjectDetectContext context)
        {
            _context = context;
        }

        // GET: api/DoiTuongVideos
        [HttpGet]
        public async Task<ActionResult<IEnumerable<DoiTuongVideo>>> GetDoiTuongVideos()
        {
            return await _context.DoiTuongVideos.ToListAsync();
        }

        // GET: api/DoiTuongVideos/5
        [HttpGet("{id}")]
        public async Task<ActionResult<DoiTuongVideo>> GetDoiTuongVideo(int id)
        {
            var doiTuongVideo = await _context.DoiTuongVideos.FindAsync(id);

            if (doiTuongVideo == null)
            {
                return NotFound();
            }

            return doiTuongVideo;
        }

        // PUT: api/DoiTuongVideos/5
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPut("{id}")]
        public async Task<IActionResult> PutDoiTuongVideo(int id, DoiTuongVideo doiTuongVideo)
        {
            if (id != doiTuongVideo.IdVideo)
            {
                return BadRequest();
            }

            _context.Entry(doiTuongVideo).State = EntityState.Modified;

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateConcurrencyException)
            {
                if (!DoiTuongVideoExists(id))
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

        // POST: api/DoiTuongVideos
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPost]
        public async Task<ActionResult<DoiTuongVideo>> PostDoiTuongVideo(DoiTuongVideo doiTuongVideo)
        {
            _context.DoiTuongVideos.Add(doiTuongVideo);
            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateException)
            {
                if (DoiTuongVideoExists(doiTuongVideo.IdVideo))
                {
                    return Conflict();
                }
                else
                {
                    throw;
                }
            }

            return CreatedAtAction("GetDoiTuongVideo", new { id = doiTuongVideo.IdVideo }, doiTuongVideo);
        }

        // DELETE: api/DoiTuongVideos/5
        [HttpDelete("{id}")]
        public async Task<IActionResult> DeleteDoiTuongVideo(int id)
        {
            var doiTuongVideo = await _context.DoiTuongVideos.FindAsync(id);
            if (doiTuongVideo == null)
            {
                return NotFound();
            }

            _context.DoiTuongVideos.Remove(doiTuongVideo);
            await _context.SaveChangesAsync();

            return NoContent();
        }

        private bool DoiTuongVideoExists(int id)
        {
            return _context.DoiTuongVideos.Any(e => e.IdVideo == id);
        }
    }
}
