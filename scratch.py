import numpy as np
from scipy.spatial.transform import Rotation as R

# 2026-08-05 15:34:39.212861
raw_opti = [-1.2437773942947388,2.042304277420044,1.8402215242385864,0.6244931817054749]
#2026-08-05 03:34:39.217410 PM CDT
raw_imu = [0.01644773595035076,-0.639499843120575,-0.0006205682875588536,0.7686148881912231]

x_rotation = R.from_euler('x', 90, degrees=True)
z_rotation = R.from_euler('z', 90, degrees=True)

# 3. Apply the rotation to your initial orientation
r_initial = R.from_quat(raw_opti)

# For a LOCAL (intrinsic) X-axis rotation, multiply on the right
# q_final_local = (r_initial * x_rotation).as_quat()

# For a GLOBAL (extrinsic) X-axis rotation, multiply on the left
r1 = x_rotation * r_initial

# print(f"Local X-axis rotated quaternion [x, y, z, w]: {q_final_local}")
# print(f"Global X-axis rotated quaternion [x, y, z, w]: {r1}")

print("---")

r_initial = R.from_quat(raw_imu)

# For a LOCAL (intrinsic) X-axis rotation, multiply on the right
# q_final_local = (r_initial * x_rotation).as_quat()


# For a GLOBAL (extrinsic) X-axis rotation, multiply on the left
r2 =  r_initial
# print(f"Global X-axis rotated quaternion [x, y, z, w]: {r2}")

needed_rotation = r1 * r2.inv()

# 3. Extract the resulting quaternion or see it in degrees
relative_quat = needed_rotation.as_quat()  # Returns [x, y, z, w]
relative_euler = needed_rotation.as_euler('xyz', degrees=True)

print(f"Needed Quaternion [x, y, z, w]: {relative_quat}")
print(f"Needed Euler angles (XYZ degrees): {relative_euler}")
