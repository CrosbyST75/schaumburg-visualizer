import numpy as np
from scipy.spatial.transform import Rotation as R

# Quaternion in (x, y, z, w) order — SciPy's default
q = [0.6244540810585022, 0.13207612931728363, -0.11715005338191986, 0.7608474493026733]
q_imu = [
    0.014679079875349998,
    -0.6387406587600708,
    -0.00015601723862346262,
    0.7692818641662598,
]

# Convert quaternion to a 3x3 rotation matrix
matrix = R.from_quat(q_imu).as_matrix()

print(matrix)
