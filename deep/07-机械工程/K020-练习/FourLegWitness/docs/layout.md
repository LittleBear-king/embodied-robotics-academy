# K020 合成四足占位包 teach-r01

仅教学静态包络，不是尺寸选型、运动装配、图纸或制造资产。未建关节、舵机、承载、安全状态和碰撞模型。

- 输入职责：source/parameters.json 是生成时的唯一尺寸输入。source/FourLegWitness.FCStd 是生成后的可查看原生快照，含锁定草图、拉伸与四个原型引用。修改输入应在隔离工作副本重建，不假定 JSON 与原生快照实时互联。
- 模型坐标：底盘下表面中心为原点，+X 前，+Y 左，+Z 上，单位毫米。底盘包络 80×60×4；脚占位 8×6×20，中心横纵坐标分别 ±32、±24；脚底 z=-20。
- 依赖：四个实例同一 FreeCAD 文档内引用 LegMaster，随包无跨文档 CAD 依赖。示意标注不代表有运动副。
- 交付：exports/FourLegWitness.step 来自原生 Chassis 与四个已定位实例，通过 FreeCAD 1.1.4 的 Import.export；不选模板 LegMaster。读回实体几何间的独立性不表示 STEP 保留原生草图、实例名或编辑关系。
- 读回：预期五实体，总包围盒 (-40,-30,-20) 到 (40,30,4) mm；总体积 23040 mm³。各实体的边界另见 checks/review_geometry.py。
- 入口：docs/sheet.svg 为示意，manifest.json 记录路径、字节指纹和生成关系。对比时按名义尺寸，勿以示意像素取值。
