import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { join } from 'node:path';

// These repository exports use plain, unquoted CSV. Fail on a schema change.
function rows(file, header) {
  const bytes = readFileSync(file);
  const text = (file.endsWith('.gz') ? gunzipSync(bytes) : bytes).toString('utf8');
  const [first, ...lines] = text.trim().split(/\r?\n/);
  const width = header.split(',').length;
  if (first !== header || text.includes('"')) throw new Error('Unexpected replay CSV schema in ' + file);
  return lines.map((line) => {
    const fields = line.split(',');
    if (fields.length !== width || fields.includes('')) throw new Error('Malformed row in ' + file);
    return fields;
  });
}

// Join at build time. Replace node IDs with local indices before shipping the quotes.
export function loadReplay() {
  const dir = join(import.meta.dirname, '../docs/supplement/hong-kong-replay/data');
  const routes = rows(join(dir, 'directions.csv.gz'),
    'start,end,district,valid_hours,reachable_hours,eligible_hours,fixed_hours,top_hours');
  const districts = [...new Set(routes.map((row) => row[2]))].sort();
  const index = new Map(routes.map(([from, to, district], i) => [from + '/' + to, [i, districts.indexOf(district)]]));
  if (index.size !== routes.length) throw new Error('Duplicate direction in Hong Kong replay');
  const hours = new Set();
  const seen = new Set();
  const offers = rows(join(dir, 'eligible-offers.csv'),
    'hour_hkt,start,end,fixed_routine,fixed_expedited,topup_routine,topup_expedited')
    .map(([time, from, to, ...quotes]) => {
      const route = index.get(from + '/' + to);
      const key = from + '/' + to + '/' + time;
      if (!route || seen.has(key) || !time.endsWith(':00:00+08:00')) throw new Error('Invalid replay hour ' + key);
      seen.add(key);
      hours.add(time);
      const cents = quotes.map(Number);
      if (!cents.every((n) => Number.isSafeInteger(n) && n >= 0) ||
          (cents[0] && cents[1]) || (cents[2] && cents[3])) throw new Error('Invalid replay offer ' + key);
      return [...route, time, ...cents];
    });
  const timeline = [...hours].sort();
  return { districts, hours: timeline, offers: offers.map(([id, d, t, ...q]) => [id, d, timeline.indexOf(t), ...q]) };
}
