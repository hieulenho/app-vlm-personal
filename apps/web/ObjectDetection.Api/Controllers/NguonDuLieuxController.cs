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
    public class NguonDuLieuxController : ControllerBase
    {
        private readonly ObjectDetectContext _context;

        public NguonDuLieuxController(ObjectDetectContext context)
        {
            _context = context;
        }

        // GET: api/NguonDuLieux
        [HttpGet]
        public async Task<ActionResult<IEnumerable<NguonDuLieu>>> GetNguonDuLieus()
        {
            return await _context.NguonDuLieus.ToListAsync();
        }

        // GET: api/NguonDuLieux/5
        [HttpGet("{id}")]
        public async Task<ActionResult<NguonDuLieu>> GetNguonDuLieu(int id)
        {
            var nguonDuLieu = await _context.NguonDuLieus.FindAsync(id);

            if (nguonDuLieu == null)
            {
                return NotFound();
            }

            return nguonDuLieu;
        }

        // PUT: api/NguonDuLieux/5
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPut("{id}")]
        public async Task<IActionResult> PutNguonDuLieu(int id, NguonDuLieu nguonDuLieu)
        {
            if (id != nguonDuLieu.IdNguonDuLieu)
            {
                return BadRequest();
            }

            _context.Entry(nguonDuLieu).State = EntityState.Modified;

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateConcurrencyException)
            {
                if (!NguonDuLieuExists(id))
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

        // POST: api/NguonDuLieux
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPost]
        public async Task<ActionResult<NguonDuLieu>> PostNguonDuLieu(NguonDuLieu nguonDuLieu)
        {
            _context.NguonDuLieus.Add(nguonDuLieu);
            await _context.SaveChangesAsync();

            return CreatedAtAction("GetNguonDuLieu", new { id = nguonDuLieu.IdNguonDuLieu }, nguonDuLieu);
        }

        // DELETE: api/NguonDuLieux/5
        [HttpDelete("{id}")]
        public async Task<IActionResult> DeleteNguonDuLieu(int id)
        {
            var nguonDuLieu = await _context.NguonDuLieus.FindAsync(id);
            if (nguonDuLieu == null)
            {
                return NotFound();
            }

            _context.NguonDuLieus.Remove(nguonDuLieu);
            await _context.SaveChangesAsync();

            return NoContent();
        }

        private bool NguonDuLieuExists(int id)
        {
            return _context.NguonDuLieus.Any(e => e.IdNguonDuLieu == id);
        }
    }
}
