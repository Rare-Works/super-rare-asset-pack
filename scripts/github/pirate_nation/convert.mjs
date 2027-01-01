// Turns <work folder>/obj/<sha256> (.gltf with everything inside as text) into <work folder>/glb/<sha256>.glb: what is there twice, needless keyframes and unused parts go, the look stays.
// Run: node convert.mjs <work folder> <folder with node_modules/@gltf-transform>
import {createRequire} from 'node:module'
import {pathToFileURL} from 'node:url'
import fs from 'node:fs'
const [work, tools] = process.argv.slice(2), need = createRequire(fs.realpathSync(tools) + '/package.json'), get = async n => import(pathToFileURL(need.resolve(n)).href)
const {NodeIO} = await get('@gltf-transform/core'), {ALL_EXTENSIONS} = await get('@gltf-transform/extensions'), {dedup, prune, resample} = await get('@gltf-transform/functions')
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS); fs.mkdirSync(work + '/glb', {recursive: true})
for (const h of fs.readdirSync(work + '/obj').filter(f => !f.endsWith('.part'))) {
  const to = `${work}/glb/${h}.glb`; if (fs.existsSync(to)) continue
  const d = await io.readJSON({json: JSON.parse(fs.readFileSync(`${work}/obj/${h}`)), resources: {}})
  await d.transform(dedup(), resample(), prune({keepLeaves: true, keepAttributes: false}))
  const [first, ...rest] = d.getRoot().listBuffers(); for (const a of d.getRoot().listAccessors()) a.setBuffer(first); rest.forEach(b => b.dispose())
  fs.writeFileSync(to + '.part', await io.writeBinary(d)); fs.renameSync(to + '.part', to)
}
