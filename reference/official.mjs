import notices from './notices.cjs';
import {compile} from '@mdx-js/mdx';
import {build} from 'esbuild';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const here=path.dirname(fileURLToPath(import.meta.url));
const plugin={name:'fluent-docs',setup(b){
 b.onResolve({filter:/^(@storybook\/addon-docs\/blocks|@fluentui\/react-storybook-addon)$/},()=>({path:'blocks',namespace:'local'}));
 b.onLoad({filter:/.*/,namespace:'local'},()=>({resolveDir:here,loader:'jsx',contents:`
 import * as React from 'react';
 export const Meta=()=>null,Title=({children})=><h1>{children}</h1>,Story=({children})=><>{children}</>,FluentCanvas=({children})=><div className="canvas">{children}</div>;
 `}));
 b.onLoad({filter:/\.mdx$/},async args=>({contents:String(await compile(fs.readFileSync(args.path),{development:false})),loader:'js'}));
}};
const result=await build({entryPoints:[path.join(here,'official.jsx')],plugins:[plugin],metafile:true,write:false,bundle:true,minify:true,legalComments:'inline',define:{'process.env.NODE_ENV':'"production"'}});
const html=`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Rufluent · Fluent 9.75.0 · Theme</title>
<style>body{margin:0}.shell{display:grid;grid-template-columns:234px minmax(0,1fr);min-height:100vh}
nav[aria-label=Theme]{position:sticky;top:0;height:100vh;border-right:1px solid #e6e6e6;padding:4px 2px;font:14px 'Segoe UI',sans-serif;overflow:auto}
nav[aria-label=Theme] :is(a,button){color:#111;background:none;text-decoration:none;padding:0 8px 0 20px;height:32px;display:flex;align-items:center;gap:4px;border:none;font:inherit;border-radius:4px;cursor:pointer}
nav[aria-label=Theme] button{padding-left:4px;font-weight:600}nav[aria-label=Theme] svg{width:16px;height:16px}nav[aria-label=Theme] a:hover{background:#f5f5f5}
nav[aria-label=Theme] a[aria-current=page]{background:#0078d4;color:white;font-weight:600}
.docs{max-width:1000px;padding:48px 40px;margin:0 auto;width:100%;box-sizing:border-box;overflow:auto}
.docs h1{font-size:32px;line-height:40px}.docs h2{margin-top:36px}.docs p{line-height:1.6}.canvas{padding:24px;border:1px solid #ddd;border-radius:4px;overflow:auto;margin:20px 0}.docs pre{background:#f5f5f5;padding:16px;overflow:auto}.designer{overflow:auto}.designer>.sbdocs-content{min-width:980px}
@media(max-width:800px){.shell{display:block}nav[aria-label=Theme]{position:static;height:auto;display:flex;flex-wrap:wrap}.docs{padding:16px}}</style><body><div id="root"></div><script>${result.outputFiles[0].text.replace(/<\/script/gi,'<\\/script')}</script>${notices(result)}</body></html>`;
fs.mkdirSync(path.join(here,'../.local'),{recursive:true});
fs.writeFileSync(path.join(here,'../.local/official.html'),html);
