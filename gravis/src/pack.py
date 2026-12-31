import base64,subprocess,pathlib
P=pathlib.Path
js=subprocess.check_output(['./node_modules/.bin/esbuild','app.js','--bundle','--minify','--legal-comments=inline']).decode()
import json
js='const SOUND_DATA='+json.dumps({f.stem:base64.b64encode(f.read_bytes()).decode() for f in P('.').glob('*.wav')})+';'+js
js=js.replace('BASE64GLB',base64.b64encode(P('../Gravis.glb').read_bytes()).decode())
P('../index.html').write_text(P('page.html').read_text().replace('/*BUNDLE*/',js).replace('</html>', '<!--'+P('./node_modules/three/LICENSE').read_text()+'--></html>'))
