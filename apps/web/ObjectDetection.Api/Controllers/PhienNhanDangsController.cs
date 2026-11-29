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
    public class PhienNhanDangsController : ControllerBase
    {
        private readonly ObjectDetectContext _context;

        public PhienNhanDangsController(ObjectDetectContext context)
        {
            _context = context;
        }

        // GET: api/PhienNhanDangs
        [HttpGet]
        public async Task<ActionResult<IEnumerable<PhienNhanDang>>> GetPhienNhanDangs()
        {
            return await _context.PhienNhanDangs.ToListAsync();
        }

        // GET: api/PhienNhanDangs/5
        [HttpGet("{id}")]
        public async Task<ActionResult<PhienNhanDang>> GetPhienNhanDang(int id)
        {
            var phienNhanDang = await _context.PhienNhanDangs.FindAsync(id);

            if (phienNhanDang == null)
            {
                return NotFound();
            }

            return phienNhanDang;
        }

        // PUT: api/PhienNhanDangs/5
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPut("{id}")]
        public async Task<IActionResult> PutPhienNhanDang(int id, PhienNhanDang phienNhanDang)
        {
            if (id != phienNhanDang.IdPhienNhanDang)
            {
                return BadRequest();
            }

            _context.Entry(phienNhanDang).State = EntityState.Modified;

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateConcurrencyException)
            {
                if (!PhienNhanDangExists(id))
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

        // POST: api/PhienNhanDangs
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPost]
        public async Task<ActionResult<PhienNhanDang>> PostPhienNhanDang(PhienNhanDang phienNhanDang)
        {
            _context.PhienNhanDangs.Add(phienNhanDang);
            await _context.SaveChangesAsync();

            return CreatedAtAction("GetPhienNhanDang", new { id = phienNhanDang.IdPhienNhanDang }, phienNhanDang);
        }

        // DELETE: api/PhienNhanDangs/5
        [HttpDelete("{id}")]
        public async Task<IActionResult> DeletePhienNhanDang(int id)
        {
            var phienNhanDang = await _context.PhienNhanDangs.FindAsync(id);
            if (phienNhanDang == null)
            {
                return NotFound();
            }

            _context.PhienNhanDangs.Remove(phienNhanDang);
            await _context.SaveChangesAsync();

            return NoContent();
        }

        private bool PhienNhanDangExists(int id)
        {
            return _context.PhienNhanDangs.Any(e => e.IdPhienNhanDang == id);
        }
    }
}
