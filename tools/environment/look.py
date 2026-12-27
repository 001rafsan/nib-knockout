# quick Cycles look: blender_run look.py -- out.png cam [samples] [blend]
import bpy,sys,math,os
from mathutils import Vector as V, Matrix as M
a=sys.argv[sys.argv.index('--')+1:]; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out')
bpy.ops.wm.open_mainfile(filepath=f'{OUT}/'+(a[3] if len(a)>3 else 'school_raw.blend')); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import lights; lights.setup(bake=False)
CAM={'corr0':((6.2,1.6,20.5),(6.2,1.45,0),60),'corr1':((6.25,1.55,8.5),(5.6,1.3,-6),60),'door':((6.0,1.6,-3.6),(0,1.2,-2.2),65),'wide':((4.1,1.75,-4.6),(-1.4,1.0,2.4),72),'eye':((0,1.22,2.35),(0,1.35,-5),58),'arena':((.55,1.25,2.6),(0,.75,1.5),45),'win':((2.6,1.5,2.9),(-4.5,1.4,.6),65),'back':((-2.6,1.6,-3.9),(1.0,1.2,5),70),'chair':((-1.2,1.05,.9),(-2.6,.55,-.2),45),'lock':((5.5,1.5,14.6),(7.3,1.2,9.0),60)}
sc=bpy.context.scene; p,t,f=CAM[a[1]]; B=lambda q:V((q[0],-q[2],q[1])); cd=bpy.data.cameras.new('c'); c=bpy.data.objects.new('c',cd); sc.collection.objects.link(c); c.location=B(p); c.rotation_euler=(B(t)-B(p)).to_track_quat('-Z','Y').to_euler(); cd.sensor_fit='VERTICAL'; cd.angle=math.radians(f*.72); cd.clip_start=.02; sc.camera=c
sc.render.resolution_x,sc.render.resolution_y=1200,750; sc.cycles.samples=int(a[2]) if len(a)>2 else 48; sc.cycles.use_denoising=True; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items] else 'None'
sc.render.filepath=os.path.abspath(a[0]); bpy.ops.render.render(write_still=True)
