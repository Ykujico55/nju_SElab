import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const require=createRequire(import.meta.url);
const runtime=process.env.CODEX_NODE_MODULES || 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1111-574-0_26.1111.574.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules';
const sharp=require(path.join(runtime,'sharp'));
const dir=path.join(root,'实验2_241220152_严书珩','UI界面');
for (const file of fs.readdirSync(dir).filter(f=>f.endsWith('.svg'))) {
  const svg=fs.readFileSync(path.join(dir,file));
  await sharp(svg,{density:144}).png().toFile(path.join(dir,file.replace(/\.svg$/,'.png')));
}
console.log('Rendered UI source SVG files to PNG.');
