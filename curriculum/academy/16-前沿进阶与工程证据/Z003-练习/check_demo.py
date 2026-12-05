from json import loads
from pathlib import Path
from sys import argv

# Independent paper tensors from squared distances; principal directions from the known two lines.
paper=(
 ('slanted','in_plane_lines','6',[['18','4'],['4','12']],'30','100',['10','20'],[[1,-2],[2,1]],3),
 ('reflected_y_coordinates','in_plane_lines','6',[['18','-4'],['-4','12']],'30','100',['10','20'],[[1,2],[2,-1]],3),
 ('equal_spread','repeated_in_plane','4',[['10','0'],['0','10']],'20','0',['10','10'],None,3),
 ('near_equal','in_plane_lines','201/50',[['252/25','1/25'],['1/25','501/50']],'201/10','1/100',['10','101/10'],[[1,-2],[2,1]],3),
 ('offset_unverified','origin_not_com','6',None,None,None,None,None,None),
 ('line_limit','in_plane_lines','2',[['0','0'],['0','8']],'8','64',['0','8'],[[1,0],[0,1]],2),
 ('irrational_gap','irrational_gap_exact_matrix','4',[['2','-2'],['-2','4']],'6','20',None,None,3),
 ('unknown_origin','frame_unverified',None,None,None,None,None,None,None),
 ('negative_mass','invalid_mass',None,None,None,None,None,None,None),
)
keys=('id','status','total_g','matrix_2d','normal_moment','gap_squared','in_plane_moments','axis_lines','rank_3d')
want={'inertia_unit':'g*mm^2','cases':[dict(zip(keys,r)) for r in paper]}
if loads(Path(argv[1]).read_text(encoding='utf-8'))!=want:
    raise SystemExit('Z003 independent paper oracle mismatch')
print('Z003 independent paper oracle passed')
