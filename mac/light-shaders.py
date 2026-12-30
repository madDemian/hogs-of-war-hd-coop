"""Lighter shaders for the Mac: less grass, softer shadows with fewer samples. Changes hd.hlsl of the HD mod 1.0.
Usage: light-shaders.py ORIGINAL TARGET"""
import sys,pathlib
s=pathlib.Path(sys.argv[1]).read_bytes().decode('utf8')
def r(a,b,n=1):
    global s;assert s.count(a)==n,(a,s.count(a));s=s.replace(a,b)
# grass: three blades of five, a little wider; the skipped ones leave before any texture is read
r('    int ring = (int)post.x, one = inst % 400;','    int ring = (int)post.x, one = inst % 400;\n    if ((id / (ring == 0 ? 15u : ring == 1 ? 9u : 3u)) % 5 > 2)\n        return o;')
r('WIDE[3] = { 1.7, 3.7, 9.5 }','WIDE[3] = { 2.3, 5.0, 12.8 }')
# soft shadows: 8 of 16 taps, 4 of 8 to find the blocker
r('[unroll] for (int i = 0; i < 16; i += 2) {\n        float2 o = DISC[i];','[unroll] for (int i = 0; i < 16; i += 4) {\n        float2 o = DISC[i];')
r('[unroll] for (int j = 0; j < 16; j++) {\n        float2 o = DISC[j];\n        s += t.SampleCmp','[unroll] for (int j = 0; j < 16; j += 2) {\n        float2 o = DISC[j];\n        s += t.SampleCmp')
r('q.z);\n    }\n    return s / 16;','q.z);\n    }\n    return s / 8;')
# ambient occlusion: 8 taps of 14
r('k < 14; k++','k < 8; k++');r('(k + 0.6) / 14.0','(k + 0.6) / 8.0');r('sum * 2.1 / 14','sum * 2.1 / 8')
# ground: noise is worked out only where it can be seen (the same picture)
r('    c *= lerp(1, 0.66 + 0.62 * fbm(float2(i.p.x + i.p.z, i.p.y * 1.4) / 34, 5), wall * smoothstep(0.08, 0.2, steep));',
  '    [branch] if (wall > 0 && steep > 0.08)\n        c *= lerp(1, 0.66 + 0.62 * fbm(float2(i.p.x + i.p.z, i.p.y * 1.4) / 34, 5), wall * smoothstep(0.08, 0.2, steep));')
r('    c = lerp(c, lerp(rock, c, 0.35), smoothstep(0.27, 0.48,','    [branch] if (steep > 0.2)\n        c = lerp(c, lerp(rock, c, 0.35), smoothstep(0.27, 0.48,')
r('    float3 sand = float3(0.66, 0.57, 0.40)','    [branch] if (s + cliff * 2.2 < 6.5) {\n    float3 sand = float3(0.66, 0.57, 0.40)')
r('    c = lerp(sand, c, smoothstep(2.0, 5.2, edge));','    c = lerp(sand, c, smoothstep(2.0, 5.2, edge));\n    }')
t=pathlib.Path(sys.argv[2]);n=t.with_suffix('.new');n.write_bytes(s.encode('utf8'));n.replace(t);print('ok')
