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
    public class KhoangThoiGianPhatHiensController : ControllerBase
    {
        private readonly ObjectDetectContext _context;

        public KhoangThoiGianPhatHiensController(ObjectDetectContext context)
        {
            _context = context;
        }

        // GET: api/KhoangThoiGianPhatHiens
        [HttpGet]
        public async Task<ActionResult<IEnumerable<KhoangThoiGianPhatHien>>> GetKhoangThoiGianPhatHiens()
        {
            return await _context.KhoangThoiGianPhatHiens.ToListAsync();
        }

        // GET: api/KhoangThoiGianPhatHiens/5
        [HttpGet("{id}")]
        public async Task<ActionResult<KhoangThoiGianPhatHien>> GetKhoangThoiGianPhatHien(int id)
        {
            var khoangThoiGianPhatHien = await _context.KhoangThoiGianPhatHiens.FindAsync(id);

            if (khoangThoiGianPhatHien == null)
            {
                return NotFound();
            }

            return khoangThoiGianPhatHien;
        }

        // PUT: api/KhoangThoiGianPhatHiens/5
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPut("{id}")]
        public async Task<IActionResult> PutKhoangThoiGianPhatHien(int id, KhoangThoiGianPhatHien khoangThoiGianPhatHien)
        {
            if (id != khoangThoiGianPhatHien.IdKhoangThoiGian)
            {
                return BadRequest();
            }

            _context.Entry(khoangThoiGianPhatHien).State = EntityState.Modified;

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateConcurrencyException)
            {
                if (!KhoangThoiGianPhatHienExists(id))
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

        // POST: api/KhoangThoiGianPhatHiens
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPost]
        public async Task<ActionResult<KhoangThoiGianPhatHien>> PostKhoangThoiGianPhatHien(KhoangThoiGianPhatHien khoangThoiGianPhatHien)
        {
            _context.KhoangThoiGianPhatHiens.Add(khoangThoiGianPhatHien);
            await _context.SaveChangesAsync();

            return CreatedAtAction("GetKhoangThoiGianPhatHien", new { id = khoangThoiGianPhatHien.IdKhoangThoiGian }, khoangThoiGianPhatHien);
        }

        // DELETE: api/KhoangThoiGianPhatHiens/5
        [HttpDelete("{id}")]
        public async Task<IActionResult> DeleteKhoangThoiGianPhatHien(int id)
        {
            var khoangThoiGianPhatHien = await _context.KhoangThoiGianPhatHiens.FindAsync(id);
            if (khoangThoiGianPhatHien == null)
            {
                return NotFound();
            }

            _context.KhoangThoiGianPhatHiens.Remove(khoangThoiGianPhatHien);
            await _context.SaveChangesAsync();

            return NoContent();
        }

        private bool KhoangThoiGianPhatHienExists(int id)
        {
            return _context.KhoangThoiGianPhatHiens.Any(e => e.IdKhoangThoiGian == id);
        }
    }
}
