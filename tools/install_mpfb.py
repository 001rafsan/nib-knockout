import bpy, sys
z=sys.argv[-1]
bpy.ops.extensions.package_install_files(filepath=z, repo='user_default', enable_on_install=True)
bpy.ops.wm.save_userpref()
print('ADDONS',[a for a in bpy.context.preferences.addons.keys() if 'mpfb' in a])
