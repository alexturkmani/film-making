from engine import *
def world():
    w = bpy.data.worlds.new('sky'); S.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links
    tc = N.new('ShaderNodeTexCoord'); sx = N.new('ShaderNodeSeparateXYZ'); cr = N.new('ShaderNodeValToRGB'); bg = N['Background']
    L.new(tc.outputs['Generated'], sx.inputs[0]); L.new(sx.outputs['Z'], cr.inputs[0]); L.new(cr.outputs[0], bg.inputs[0])
    e = cr.color_ramp.elements
    for p, c in ((0,(.55,.80,.95)),(.05,(.50,.77,.96)),(.2,(.20,.52,.90)),(.5,(.06,.28,.74)),(1,(.03,.14,.52))):
        q = e[0] if p == 0 else e[-1] if p == 1 else e.new(p); q.position = p; q.color = (*c, 1)
    bg.inputs[1].default_value = 1
def render_settings(w, h, spp):
    S.render.engine = 'CYCLES'; c = S.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = False; c.use_denoising = False
    c.max_bounces = 0; c.transparent_max_bounces = 8; c.filter_width = 1.3; c.pixel_filter_type = 'GAUSSIAN'
    r = S.render; r.resolution_x = w; r.resolution_y = h; r.use_persistent_data = True; r.use_motion_blur = False; S.view_settings.view_transform = 'Standard'
    vl = S.view_layers[0]; vl.use_pass_z = True; vl.use_pass_normal = True; vl.use_pass_object_index = True
    r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'ZIP'
def camera():
    d = bpy.data.cameras.new('cam'); d.clip_end = 900; d.clip_start = .05; c = Dyn('cam', d); S.camera = c.o; return c
def aim(pos, tgt, roll=0):
    q = (V(tgt)-V(pos)).to_track_quat('-Z','Y')
    return Matrix.Translation(V(pos)) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
