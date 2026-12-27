# Shared light rig. Units: runtime light intensity = W/m2 here.
import bpy,math,os
from mathutils import Vector as V
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out')
ELEV=math.radians(25); AZ=.28  # sun travels +X, down, slightly -Z
SUN_DIR=V((math.cos(ELEV)/math.hypot(1,AZ),-math.sin(ELEV),-AZ*math.cos(ELEV)/math.hypot(1,AZ)))  # runtime coords
SUN=8.5; SUN_COL=(1,.86,.68); SKY=1.3; LED=13.0
B=lambda q:V((q[0],-q[2],q[1]))
WINDOWS=[('x',-4.80,-4.55,-.62,.85,3.05),('x',-4.80,-.18,4.55,.85,3.05)]+[('x',4.36,a,a+2,.46,2.70) for a in(10.8,13.1,15.4,17.7)]+[('z',-7.25,4.95,7.45,0,2.5),('zz',22.25,5.2,7.2,0,2.4)]
def setup(bake=True,sun=True,sky=True):
    sc=bpy.context.scene; sc.render.engine='CYCLES'; p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='METAL'; p.get_devices()
    for d in p.devices: d.use=d.type=='METAL'
    sc.cycles.device='GPU'; sc.cycles.max_bounces=10; sc.cycles.diffuse_bounces=8; sc.cycles.glossy_bounces=3; sc.cycles.sample_clamp_indirect=8; sc.cycles.caustics_reflective=False; sc.cycles.caustics_refractive=False
    for o in sc.objects:
        if o.name.startswith(('glass_','door_glass')) and not o.name.endswith('frost'): o.hide_render=bake; o.visible_shadow=False; o.visible_diffuse=False
        if o.name.startswith(('class_decal','corr_decal','glass_frost')): o.visible_shadow=False; o.visible_diffuse=False
        if o.name in('class_shell','corr_shell'): pass
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; L=nt.links.new
    pano=f'{OUT}/exterior.exr'
    if os.path.exists(pano):
        e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(pano,check_existing=True); L(e.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=SKY if sky else 0
    else:
        g=nt.nodes.new('ShaderNodeTexGradient'); r=nt.nodes.new('ShaderNodeValToRGB'); s=nt.nodes.new('ShaderNodeSeparateXYZ'); c=nt.nodes.new('ShaderNodeTexCoord'); L(c.outputs['Generated'],s.inputs[0]); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=-1; L(s.outputs[2],mr.inputs[0]); L(mr.outputs[0],r.inputs[0]); L(r.outputs[0],bg.inputs[0]); e=r.color_ramp.elements; e[0].position=.49; e[0].color=(.16,.2,.10,1); e[1].position=.51; e[1].color=(.85,.93,1,1); bg.inputs[1].default_value=SKY if sky else 0
    if sky:
        for i,(ax,at,a,b,c,d) in enumerate(WINDOWS):
            l=bpy.data.lights.new(f'portal{i}','AREA'); l.shape='RECTANGLE'; l.size=b-a; l.size_y=d-c; l.cycles.is_portal=True; o=bpy.data.objects.new(l.name,l); sc.collection.objects.link(o); m=((a+b)/2,(c+d)/2)
            o.location=B((at,m[1],m[0]) if ax=='x' else (m[0],m[1],at)); n=B((1,0,0) if ax=='x' else ((0,0,1) if ax=='z' else (0,0,-1))); o.rotation_euler=n.to_track_quat('-Z','Z' if 0 else 'Y').to_euler()
    if sun:
        l=bpy.data.lights.new('sun','SUN'); l.energy=SUN; l.color=SUN_COL; l.angle=math.radians(.6); o=bpy.data.objects.new('sun',l); sc.collection.objects.link(o); o.rotation_euler=B(SUN_DIR).to_track_quat('-Z','Y').to_euler()
    for m in bpy.data.materials:
        n=m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
        if n and m.name in('led','glow'): n.inputs['Emission Strength'].default_value=(LED if m.name=='led' else .9)*(1 if sky else 0)
