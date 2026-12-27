import bpy
from bl_ext.user_default.mpfb.services.locationservice import LocationService as L
print("USERDATA", L.get_user_data())
import bl_ext.user_default.mpfb as m, os
print("MOD", os.path.dirname(m.__file__))
print("SERV", sorted(os.listdir(os.path.dirname(m.__file__)+"/services")))
