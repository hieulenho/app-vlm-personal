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
    public class DoiTuongAnhsController : ControllerBase
    {
        private readonly ObjectDetectContext _context;

        public DoiTuongAnhsController(ObjectDetectContext context)
        {
            _context = context;
        }

        // GET: api/DoiTuongAnhs
        [HttpGet]
        public async Task<ActionResult<IEnumerable<DoiTuongAnh>>> GetDoiTuongAnhs()
        {
            return await _context.DoiTuongAnhs.ToListAsync();
        }

        // GET: api/DoiTuongAnhs/5
        [HttpGet("{id}")]
        public async Task<ActionResult<DoiTuongAnh>> GetDoiTuongAnh(int id)
        {
            var doiTuongAnh = await _context.DoiTuongAnhs.FindAsync(id);

            if (doiTuongAnh == null)
            {
                return NotFound();
            }

            return doiTuongAnh;
        }

        // PUT: api/DoiTuongAnhs/5
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPut("{id}")]
        public async Task<IActionResult> PutDoiTuongAnh(int id, DoiTuongAnh doiTuongAnh)
        {
            if (id != doiTuongAnh.IdAnh)
            {
                return BadRequest();
            }

            _context.Entry(doiTuongAnh).State = EntityState.Modified;

            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateConcurrencyException)
            {
                if (!DoiTuongAnhExists(id))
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

        // POST: api/DoiTuongAnhs
        // To protect from overposting attacks, see https://go.microsoft.com/fwlink/?linkid=2123754
        [HttpPost]
        public async Task<ActionResult<DoiTuongAnh>> PostDoiTuongAnh(DoiTuongAnh doiTuongAnh)
        {
            _context.DoiTuongAnhs.Add(doiTuongAnh);
            try
            {
                await _context.SaveChangesAsync();
            }
            catch (DbUpdateException)
            {
                if (DoiTuongAnhExists(doiTuongAnh.IdAnh))
                {
                    return Conflict();
                }
                else
                {
                    throw;
                }
            }

            return CreatedAtAction("GetDoiTuongAnh", new { id = doiTuongAnh.IdAnh }, doiTuongAnh);
        }

        // DELETE: api/DoiTuongAnhs/5
        [HttpDelete("{id}")]
        public async Task<IActionResult> DeleteDoiTuongAnh(int id)
        {
            var doiTuongAnh = await _context.DoiTuongAnhs.FindAsync(id);
            if (doiTuongAnh == null)
            {
                return NotFound();
            }

            _context.DoiTuongAnhs.Remove(doiTuongAnh);
            await _context.SaveChangesAsync();

            return NoContent();
        }

        private bool DoiTuongAnhExists(int id)
        {
            return _context.DoiTuongAnhs.Any(e => e.IdAnh == id);
        }
    }
}
