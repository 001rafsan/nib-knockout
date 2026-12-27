# Development head (used only until assets-src/build/heads/{id}.blend exist): MPFB default young adults.
import bpy,sys
from bl_ext.user_default.mpfb.services.humanservice import HumanService as H
from bl_ext.user_default.mpfb.services.targetservice import TargetService as T
out=sys.argv[sys.argv.index('--')+1]
for name,g in (('dev_m',1.0),('dev_f',0.0)):
    bpy.ops.wm.read_factory_settings(use_empty=True) if False else [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
    d=T.get_default_macro_info_dict(); d['gender']=g; d['age']=.5; d['race']={'asian':.4,'caucasian':.5,'african':.1}
    b=H.create_human(macro_detail_dict=d); HumanService=H
    H.add_builtin_rig(b,'game_engine')
    b.name='body'
    # bake shape keys
    bpy.context.view_layer.objects.active=b
    print(name,len(b.data.vertices),[m.name for m in b.modifiers],b.data.uv_layers.keys(), len(b.vertex_groups))
    zs=[v.co.z for v in b.data.vertices]; print(min(zs),max(zs))
    bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{name}.blend')
