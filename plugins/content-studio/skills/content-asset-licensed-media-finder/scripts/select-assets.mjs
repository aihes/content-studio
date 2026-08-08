#!/usr/bin/env node
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {existsSync} from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import process from 'node:process';

function args(argv){const out={};for(let i=0;i<argv.length;i+=1)if(argv[i].startsWith('--'))out[argv[i].slice(2)]=argv[i+1]?.startsWith('--')?true:argv[++i]??true;return out;}
async function loadEnv(file){if(!file||!existsSync(file))return;for(const line of(await readFile(file,'utf8')).split(/\r?\n/)){const m=line.match(/^([A-Z0-9_]+)=(.*)$/);if(m&&!process.env[m[1]])process.env[m[1]]=m[2].replace(/^['"]|['"]$/g,'');}}
const cli=args(process.argv.slice(2));const defaultEnv=path.join(os.homedir(),'.config','content-studio','media-assets.env');await loadEnv(path.resolve(String(cli.env||process.env.MEDIA_ASSET_ENV||defaultEnv)));
if(!cli.manifest||!cli.ids)throw new Error('--manifest and --ids are required');
const manifestPath=path.resolve(String(cli.manifest));const root=path.dirname(manifestPath);const manifest=JSON.parse(await readFile(manifestPath,'utf8'));const ids=new Set(String(cli.ids).split(',').map(x=>x.trim()).filter(Boolean));const originals=path.join(root,'originals');await mkdir(originals,{recursive:true});
const summary=[];
for(const asset of manifest.assets){
  if(!ids.has(asset.key))continue;
  if(asset.eligibility==='preview_only'){summary.push({key:asset.key,status:'blocked',message:'Original download blocked by license policy.'});continue;}
  let url=asset.downloadUrl;
  const headers={};
  if(asset.provider==='wikimedia'){
    headers['User-Agent']='AIContentStudio/0.1 (https://example.com; local licensed-media curation)';
    headers.Accept='image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8';
    const fileName=asset.sourceUrl?.match(/\/wiki\/File:(.+)$/)?.[1];
    if(fileName)url=`https://commons.wikimedia.org/wiki/Special:Redirect/file/${fileName}`;
  }
  if(asset.provider==='unsplash'){
    if(!process.env.UNSPLASH_ACCESS_KEY||!asset.downloadLocation){summary.push({key:asset.key,status:'failed',message:'Unsplash tracking configuration missing.'});continue;}
    const tracked=await fetch(asset.downloadLocation,{headers:{Authorization:`Client-ID ${process.env.UNSPLASH_ACCESS_KEY}`}});if(!tracked.ok){summary.push({key:asset.key,status:'failed',message:`Unsplash tracking failed: ${tracked.status}`});continue;}url=(await tracked.json()).url||url;
  }
  if(asset.provider==='freesound'){
    if(!process.env.FREESOUND_OAUTH_TOKEN||!url){summary.push({key:asset.key,status:'preview_only',message:'Freesound OAuth token required for originals.'});continue;}headers.Authorization=`Bearer ${process.env.FREESOUND_OAUTH_TOKEN}`;
  }
  if(!url){summary.push({key:asset.key,status:'failed',message:'Provider did not supply a download URL.'});continue;}
  try{
    const response=await fetch(url,{headers,redirect:'follow',signal:AbortSignal.timeout(60_000)});if(!response.ok)throw new Error(`HTTP ${response.status}`);
    const contentType=response.headers.get('content-type')||'';const ext=contentType.includes('video')?'mp4':contentType.includes('audio')?'mp3':contentType.includes('gif')?'gif':contentType.includes('png')?'png':'jpg';const file=`${asset.provider}-${asset.assetId}.${ext}`.replace(/[^a-zA-Z0-9._-]/g,'_');await writeFile(path.join(originals,file),Buffer.from(await response.arrayBuffer()));asset.selected=true;asset.localOriginalPath=`originals/${file}`;summary.push({key:asset.key,status:'downloaded',path:asset.localOriginalPath,attribution:asset.attribution});
  }catch(error){summary.push({key:asset.key,status:'failed',message:error.message});}
}
await writeFile(manifestPath,`${JSON.stringify(manifest,null,2)}\n`);console.log(JSON.stringify(summary,null,2));if(summary.some(x=>x.status==='failed'))process.exitCode=1;
