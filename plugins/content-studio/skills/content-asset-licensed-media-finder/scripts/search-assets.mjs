#!/usr/bin/env node
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import process from 'node:process';
import {classifyLicense, licenseFlags} from './license.mjs';

function args(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i += 1) if (argv[i].startsWith('--')) out[argv[i].slice(2)] = argv[i + 1]?.startsWith('--') ? true : argv[++i] ?? true;
  return out;
}

async function loadEnv(file) {
  if (!file || !existsSync(file)) return;
  for (const line of (await readFile(file, 'utf8')).split(/\r?\n/)) {
    const match = line.match(/^([A-Z0-9_]+)=(.*)$/);
    if (match && !process.env[match[1]]) process.env[match[1]] = match[2].replace(/^['"]|['"]$/g, '');
  }
}

const cli = args(process.argv.slice(2));
const defaultEnv = path.join(os.homedir(), '.config', 'content-studio', 'media-assets.env');
await loadEnv(path.resolve(String(cli.env || process.env.MEDIA_ASSET_ENV || defaultEnv)));
const query = String(cli.query || '').trim();
if (!query) throw new Error('--query is required');
const types = String(cli.types || 'video,image,audio,gif').split(',').map((x) => x.trim()).filter(Boolean);
const orientation = String(cli.orientation || 'all');
const limit = Math.max(1, Math.min(60, Number(cli.limit || 6)));
const defaultOutput = process.env.CONTENT_STUDIO_OUTPUT_DIR || path.join('outputs', 'content-studio', 'content-asset-licensed-media-finder');
const output = path.resolve(String(cli.output || defaultOutput));
const requestedProviders = cli.providers ? String(cli.providers).split(',').map((x) => x.trim().toLowerCase()) : null;
const perProvider = Math.max(3, Math.ceil(limit / 2));

const providers = [];
const results = new Map();
const addProvider = (provider, status, message, count = 0) => providers.push({provider, status, message, count});
const enabled = (name) => !requestedProviders || requestedProviders.includes(name);
const list = (name) => results.get(name) || [];
const interleaveTypes = (items) => {
  const groups = types.map((type) => items.filter((item) => item.type === type));
  const ordered = [];
  let index = 0;
  while (groups.some((group) => group[index])) {
    for (const group of groups) if (group[index]) ordered.push(group[index]);
    index += 1;
  }
  return ordered;
};

async function json(url, options) {
  const response = await fetch(url, {...options, signal: AbortSignal.timeout(20_000)});
  const text = await response.text();
  if (!response.ok) throw new Error(`Provider request failed with HTTP ${response.status}`);
  try { return JSON.parse(text); } catch { throw new Error('Provider returned invalid JSON'); }
}

function makeAsset(input) {
  const flags = {...licenseFlags(input.license), ...input};
  const eligibility = input.eligibility || classifyLicense(flags);
  return {
    key: `${input.provider}:${input.assetId}`,
    provider: input.provider,
    assetId: String(input.assetId),
    type: input.type,
    title: input.title || `${input.provider} ${input.assetId}`,
    creator: input.creator || 'Unknown creator',
    sourceUrl: input.sourceUrl,
    previewUrl: input.previewUrl,
    downloadUrl: input.downloadUrl || null,
    downloadLocation: input.downloadLocation || null,
    width: input.width || null,
    height: input.height || null,
    duration: input.duration || null,
    orientation: input.orientation || null,
    license: input.license || 'unknown',
    licenseUrl: input.licenseUrl || null,
    attribution: input.attribution || `${input.title || input.assetId} by ${input.creator || 'Unknown creator'} via ${input.provider}`,
    attributionRequired: Boolean(flags.attributionRequired),
    commercialUse: flags.commercialUse !== false,
    modificationAllowed: flags.modificationAllowed !== false,
    eligibility,
    previewCached: false,
    localPreviewPath: null,
    selected: false,
    localOriginalPath: null,
    usedIn: [],
  };
}

async function run(name, configured, fn) {
  if (!enabled(name)) return;
  if (!configured) return addProvider(name, 'missing_credentials', 'Provider credentials are not configured.');
  try {
    const items = await fn();
    results.set(name, interleaveTypes(items));
    addProvider(name, 'passed', items.length ? 'Search returned candidates.' : 'No matching candidates.', items.length);
  } catch (error) {
    addProvider(name, 'failed', error instanceof Error ? error.message : String(error));
  }
}

await Promise.all([
  run('pexels', process.env.PEXELS_API_KEY, async () => {
    const items = [];
    if (types.includes('video')) {
      const u = new URL('https://api.pexels.com/v1/videos/search'); u.searchParams.set('query', query); u.searchParams.set('per_page', perProvider); if (orientation !== 'all') u.searchParams.set('orientation', orientation);
      const body = await json(u, {headers: {Authorization: process.env.PEXELS_API_KEY}});
      for (const v of body.videos || []) { const files = v.video_files.filter((f) => f.file_type === 'video/mp4'); const f = files.find((x) => x.width >= 720 && x.width <= 1920) || files[0]; if (f) items.push(makeAsset({provider:'pexels',assetId:v.id,type:'video',title:`Pexels video ${v.id}`,creator:v.user?.name,sourceUrl:v.url,previewUrl:f.link,downloadUrl:f.link,width:f.width,height:f.height,duration:v.duration,license:'Pexels License',licenseUrl:'https://www.pexels.com/license/'})); }
    }
    if (types.includes('image')) {
      const u = new URL('https://api.pexels.com/v1/search'); u.searchParams.set('query', query); u.searchParams.set('per_page', perProvider); if (orientation !== 'all') u.searchParams.set('orientation', orientation);
      const body = await json(u, {headers: {Authorization: process.env.PEXELS_API_KEY}});
      for (const p of body.photos || []) items.push(makeAsset({provider:'pexels',assetId:p.id,type:'image',title:p.alt,creator:p.photographer,sourceUrl:p.url,previewUrl:p.src?.medium,downloadUrl:p.src?.original,width:p.width,height:p.height,license:'Pexels License',licenseUrl:'https://www.pexels.com/license/'}));
    }
    return items;
  }),
  run('pixabay', process.env.PIXABAY_API_KEY, async () => {
    const items = [];
    if (types.includes('video')) { const u=new URL('https://pixabay.com/api/videos/');u.searchParams.set('key',process.env.PIXABAY_API_KEY);u.searchParams.set('q',query);u.searchParams.set('per_page',perProvider);u.searchParams.set('safesearch','true');const b=await json(u);for(const v of b.hits||[]){const f=v.videos?.small||v.videos?.tiny||v.videos?.medium;items.push(makeAsset({provider:'pixabay',assetId:v.id,type:'video',title:v.tags,creator:v.user,sourceUrl:v.pageURL,previewUrl:f?.url,downloadUrl:v.videos?.large?.url||v.videos?.medium?.url,width:f?.width,height:f?.height,duration:v.duration,license:'Pixabay Content License',licenseUrl:'https://pixabay.com/service/license-summary/'}));}}
    if (types.includes('image')) { const u=new URL('https://pixabay.com/api/');u.searchParams.set('key',process.env.PIXABAY_API_KEY);u.searchParams.set('q',query);u.searchParams.set('per_page',perProvider);u.searchParams.set('safesearch','true');if(orientation!=='all')u.searchParams.set('orientation',orientation==='portrait'?'vertical':'horizontal');const b=await json(u);for(const p of b.hits||[])items.push(makeAsset({provider:'pixabay',assetId:p.id,type:'image',title:p.tags,creator:p.user,sourceUrl:p.pageURL,previewUrl:p.webformatURL,downloadUrl:p.largeImageURL,width:p.imageWidth,height:p.imageHeight,license:'Pixabay Content License',licenseUrl:'https://pixabay.com/service/license-summary/'}));}
    return items;
  }),
  run('coverr', process.env.COVERR_API_KEY, async () => {
    if (!types.includes('video')) return [];
    const u = new URL('https://api.coverr.co/videos');
    u.searchParams.set('query', query);
    u.searchParams.set('page_size', perProvider);
    const search = await json(u, {headers: {Authorization: `Bearer ${process.env.COVERR_API_KEY}`}});
    const details = await Promise.all((search.hits || []).map((hit) => json(
      new URL(`https://api.coverr.co/videos/${encodeURIComponent(hit.id)}`),
      {headers: {Authorization: `Bearer ${process.env.COVERR_API_KEY}`}},
    )));
    return details.map((v) => makeAsset({
      provider: 'coverr',
      assetId: v.id,
      type: 'video',
      title: v.title,
      creator: 'Coverr contributor',
      sourceUrl: `https://coverr.co/search?q=${encodeURIComponent(query)}`,
      previewUrl: v.urls?.mp4_preview || v.urls?.mp4,
      downloadUrl: v.urls?.mp4_download || v.urls?.mp4,
      width: v.max_width,
      height: v.max_height,
      duration: Number(v.duration) || null,
      orientation: v.is_vertical ? 'portrait' : 'landscape',
      license: 'Coverr API License',
      licenseUrl: 'https://coverr.co/license',
      attribution: `${v.title} via Coverr (coverr.co)`,
      attributionRequired: true,
      eligibility: 'conditional',
    }));
  }),
  run('unsplash', process.env.UNSPLASH_ACCESS_KEY, async () => {
    if (!types.includes('image')) return [];
    const u=new URL('https://api.unsplash.com/search/photos');u.searchParams.set('query',query);u.searchParams.set('per_page',perProvider);if(orientation!=='all')u.searchParams.set('orientation',orientation);const b=await json(u,{headers:{Authorization:`Client-ID ${process.env.UNSPLASH_ACCESS_KEY}`}});
    return (b.results||[]).map((p)=>makeAsset({provider:'unsplash',assetId:p.id,type:'image',title:p.alt_description||p.description,creator:p.user?.name,sourceUrl:p.links?.html,previewUrl:p.urls?.small,downloadUrl:p.urls?.full,downloadLocation:p.links?.download_location,width:p.width,height:p.height,license:'Unsplash License',licenseUrl:'https://unsplash.com/license'}));
  }),
  run('freesound', process.env.FREESOUND_API_KEY, async () => {
    if (!types.includes('audio')) return [];
    const u=new URL('https://freesound.org/apiv2/search/');u.searchParams.set('query',query);u.searchParams.set('token',process.env.FREESOUND_API_KEY);u.searchParams.set('page_size',perProvider);u.searchParams.set('fields','id,name,username,license,previews,duration,url,download');const b=await json(u);
    return (b.results||[]).map((s)=>{const flags=licenseFlags(s.license);return makeAsset({provider:'freesound',assetId:s.id,type:'audio',title:s.name,creator:s.username,sourceUrl:s.url,previewUrl:s.previews?.['preview-hq-mp3']||s.previews?.['preview-lq-mp3'],downloadUrl:process.env.FREESOUND_OAUTH_TOKEN?s.download:null,duration:s.duration,license:s.license,licenseUrl:s.license,...flags,attribution:`${s.name} by ${s.username} via Freesound (${s.license})`});});
  }),
  run('giphy', process.env.GIPHY_API_KEY, async () => {
    if (!types.includes('gif')) return [];
    const u=new URL('https://api.giphy.com/v1/gifs/search');u.searchParams.set('api_key',process.env.GIPHY_API_KEY);u.searchParams.set('q',query);u.searchParams.set('limit',perProvider);u.searchParams.set('rating','g');const b=await json(u);
    return (b.data||[]).map((g)=>makeAsset({provider:'giphy',assetId:g.id,type:'gif',title:g.title,creator:g.username||'GIPHY creator',sourceUrl:g.url,previewUrl:g.images?.downsized?.url||g.images?.original?.url,width:Number(g.images?.downsized?.width),height:Number(g.images?.downsized?.height),license:'GIPHY API Terms',licenseUrl:'https://developers.giphy.com/docs/api/terms/',eligibility:'preview_only',commercialUse:false}));
  }),
  run('openverse', true, async () => {
    const items=[];
    for(const type of types.filter((x)=>x==='image'||x==='audio')){const u=new URL(`https://api.openverse.org/v1/${type==='image'?'images':'audio'}/`);u.searchParams.set('q',query);u.searchParams.set('page_size',perProvider);const b=await json(u);for(const x of b.results||[]){const flags=licenseFlags(x.license);items.push(makeAsset({provider:'openverse',assetId:x.id,type,title:x.title,creator:x.creator,sourceUrl:x.foreign_landing_url||x.detail_url,previewUrl:type==='image'?(x.thumbnail||x.url):(x.audio_set?.url||x.url),downloadUrl:x.url,width:x.width,height:x.height,duration:x.duration,license:String(x.license||'unknown').toUpperCase(),licenseUrl:x.license_url,...flags}));}}
    return items;
  }),
  run('wikimedia', true, async () => {
    const u=new URL('https://commons.wikimedia.org/w/api.php');Object.entries({action:'query',generator:'search',gsrsearch:query,gsrnamespace:'6',gsrlimit:String(Math.max(perProvider*3,10)),prop:'imageinfo',iiprop:'url|mime|size|extmetadata',format:'json',origin:'*'}).forEach(([k,v])=>u.searchParams.set(k,v));const b=await json(u);const items=[];
    for(const p of Object.values(b.query?.pages||{})){const i=p.imageinfo?.[0];if(!i)continue;const mime=i.mime||'';const type=mime.startsWith('video/')?'video':mime.startsWith('audio/')?'audio':mime.startsWith('image/')?'image':null;if(!type||!types.includes(type))continue;const m=i.extmetadata||{};const license=m.LicenseShortName?.value||'unknown';const flags=licenseFlags(license);items.push(makeAsset({provider:'wikimedia',assetId:p.pageid,type,title:p.title?.replace(/^File:/,''),creator:(m.Artist?.value||'Wikimedia contributor').replace(/<[^>]+>/g,''),sourceUrl:i.descriptionurl,previewUrl:i.thumburl||i.url,downloadUrl:i.url,width:i.width,height:i.height,license,licenseUrl:m.LicenseUrl?.value,...flags,attributionRequired:true}));if(items.length>=perProvider)break;}
    return items;
  }),
]);

for (const name of ['adobe-stock','shutterstock']) if (enabled(name)) addProvider(name,'placeholder','Paid search and licensing are intentionally not automated.');

const names=[...results.keys()];const assets=[];let index=0;while(assets.length<limit&&names.some((n)=>list(n)[index])){for(const name of names){if(list(name)[index]&&assets.length<limit)assets.push(list(name)[index]);}index+=1;}
const previews=path.join(output,'previews');await mkdir(previews,{recursive:true});
await Promise.all(assets.map(async(a)=>{if(!a.previewUrl||['unsplash','giphy'].includes(a.provider))return;try{const r=await fetch(a.previewUrl,{signal:AbortSignal.timeout(30_000)});if(!r.ok)return;const ext=a.type==='video'?'mp4':a.type==='audio'?'mp3':a.type==='gif'?'gif':'jpg';const file=`${a.provider}-${String(a.assetId).replace(/[^a-zA-Z0-9_-]/g,'_')}.${ext}`;await writeFile(path.join(previews,file),Buffer.from(await r.arrayBuffer()));a.localPreviewPath=`previews/${file}`;a.previewCached=true;}catch{}}));

const manifest={version:1,query,types,orientation,generatedAt:new Date().toISOString(),providers,assets};
await writeFile(path.join(output,'asset-manifest.json'),`${JSON.stringify(manifest,null,2)}\n`);
const escaped=JSON.stringify(manifest).replaceAll('<','\\u003c');
const html=`<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>素材审片台 · ${query}</title><style>:root{--bg:#11110f;--panel:#1b1b18;--text:#edeadf;--muted:#99978d;--acid:#d8ff3e;--line:#383831}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:"Avenir Next","PingFang SC",sans-serif}header{padding:32px 4vw 22px;border-bottom:1px solid var(--line)}h1{font:400 clamp(34px,5vw,68px) Georgia,"Songti SC",serif;margin:4px 0}.sub,.meta{color:var(--muted);font:12px ui-monospace,monospace}.tools{display:flex;gap:8px;flex-wrap:wrap;padding:14px 4vw;border-bottom:1px solid var(--line)}button{background:transparent;border:1px solid var(--line);color:var(--text);padding:8px 12px;cursor:pointer}button.active,button:hover{border-color:var(--acid);color:var(--acid)}.selection{display:none;position:sticky;top:0;z-index:5;padding:12px 4vw;background:var(--acid);color:var(--bg);font:11px/1.5 ui-monospace,monospace;word-break:break-all}.selection.show{display:block}main{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1px;background:var(--line)}article{background:var(--panel)}.media{aspect-ratio:9/11;background:#080807;display:grid;place-items:center;overflow:hidden}.media img,.media video{width:100%;height:100%;object-fit:cover}.media audio{width:86%}.body{padding:14px}.top{display:flex;justify-content:space-between;gap:8px}.tag{color:var(--acid);font:700 10px ui-monospace,monospace;text-transform:uppercase}.status{font:10px ui-monospace,monospace}.preview_only{color:#ff886f}.conditional{color:#ffd36a}.usable{color:#a6ef74}h2{font-size:14px;margin:10px 0 5px}.body a{color:var(--text);font-size:11px}.select{display:flex;gap:8px;align-items:center;margin-top:12px;font:11px ui-monospace,monospace}@media(max-width:900px){main{grid-template-columns:repeat(2,1fr)}}@media(max-width:560px){main{grid-template-columns:1fr}}</style></head><body><header><div class="sub">AI CONTENT STUDIO / MEDIA SEARCH</div><h1>素材审片台</h1><div class="sub">${query} · ${assets.length} candidates</div></header><div class="tools"><button data-filter="all" class="active">全部</button>${[...new Set(assets.map(a=>a.provider))].map(p=>`<button data-filter="${p}">${p}</button>`).join('')}<button id="play">播放全部</button></div><div id="selection" class="selection"></div><main id="grid"></main><script id="data" type="application/json">${escaped}</script><script>const m=JSON.parse(document.querySelector('#data').textContent),g=document.querySelector('#grid'),s=document.querySelector('#selection');function media(a){const u=a.localPreviewPath||a.previewUrl;if(!u)return '<div class="meta">No preview</div>';if(a.type==='video')return '<video controls muted playsinline preload="metadata" src="'+u+'"></video>';if(a.type==='audio')return '<audio controls preload="metadata" src="'+u+'"></audio>';return '<img loading="lazy" src="'+u+'" alt="">'}g.innerHTML=m.assets.map(a=>'<article data-provider="'+a.provider+'"><div class="media">'+media(a)+'</div><div class="body"><div class="top"><span class="tag">'+a.provider+' / '+a.type+'</span><span class="status '+a.eligibility+'">'+(a.localOriginalPath?'downloaded':a.eligibility)+'</span></div><h2>'+a.title+'</h2><div class="meta">'+a.creator+' · '+(a.license||'unknown')+'</div>'+(a.sourceUrl?'<a target="_blank" rel="noopener" href="'+a.sourceUrl+'">查看来源 ↗</a>':'')+'<label class="select"><input type="checkbox" value="'+a.key+'">选择 '+a.key+'</label></div></article>').join('');document.querySelectorAll('[data-filter]').forEach(b=>b.onclick=()=>{document.querySelectorAll('[data-filter]').forEach(x=>x.classList.remove('active'));b.classList.add('active');document.querySelectorAll('article').forEach(x=>x.hidden=b.dataset.filter!=='all'&&x.dataset.provider!==b.dataset.filter)});document.querySelectorAll('input[type=checkbox]').forEach(c=>c.onchange=()=>{const ids=[...document.querySelectorAll('input:checked')].map(x=>x.value);s.classList.toggle('show',ids.length>0);s.textContent=ids.length?'已选择 '+ids.length+' 条 · --ids '+ids.join(','):''});let p=false;document.querySelector('#play').onclick=()=>{p=!p;document.querySelectorAll('video,audio').forEach(v=>p?v.play().catch(()=>{}):v.pause());document.querySelector('#play').textContent=p?'全部暂停':'播放全部'};</script></body></html>`;
await writeFile(path.join(output,'index.html'),html);
console.log(JSON.stringify({output,manifest:path.join(output,'asset-manifest.json'),preview:path.join(output,'index.html'),assets:assets.length,providers},null,2));
