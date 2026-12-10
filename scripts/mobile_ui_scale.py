"""Guard NULL GUI/text shaders in IFC22's setUIScale uniform updates.

On macOS and iOS, GL4ES/ANGLE runs with legacy raster fonts (GL_EXT_texture_array
is not advertised), so IFC22 skips creating embedded/text and leaves g_textShader
(0x1046cef8) NULL. In setUIScale (loc_100457D6), the original code only skips
glUseProgram() when g_textShader is NULL and falls into loc_100457FF, calling
Shader::uniforms["uiScale"] (0x10032dc0) with this == NULL and faulting at
[edi + 0x22] (loc_10032DE7). Route NULL g_textShader straight to the setUIScale
epilogue (loc_1004584E), and likewise guard NULL g_guiShader (0x1046cefc) in
loc_10045761.
"""
import hashlib
import pathlib
from console_fade_inputs import definition

R = pathlib.Path(__file__).resolve().parents[1]
IFC22_SHA256 = 'eaf5a42d301cc64a6e526aa49a82dbaefe655ed1ac0ba67939d0bab2fb6ab607'
BODY_SHA = {
    'loc_10045761': '33fcb8803f9783da58120ef6d4c6b7598a7708275cd2b9b3b3115d7edbbe7275',
    'loc_100457D6': '769afb9de273636cf22c3bd6de4c1638e1d0a90108bfe60e638785c081b707a0',
    'loc_1004584E': '8c177bacf1baae1e9fda9eb239d4cde35d1efec309abf755f792c2669ed260a3',
}


def translate(text, *, verify_image=True):
    if verify_image:
        assert hashlib.sha256((R / 'ref/qol/IFC22.dll').read_bytes()).hexdigest() == IFC22_SHA256
    for name, digest in BODY_SHA.items():
        assert hashlib.sha256(definition(text, name).encode()).hexdigest() == digest, name

    # 1. loc_100457D6: when g_textShader ([0x1046cef8]) is NULL, skip updating
    #    its uiScale uniform (loc_100457FF) and jump to the setUIScale epilogue.
    text_body = definition(text, 'loc_100457D6')
    old_text = (
        'l_1:\n'
        'musttail call fastcc void @loc_100457FF(%_cpu* %cpu) nounwind\n'
        'ret void'
    )
    new_text = (
        'l_1:\n'
        'musttail call fastcc void @loc_1004584E(%_cpu* %cpu) nounwind\n'
        'ret void'
    )
    assert text_body.count(old_text) == 1
    result = text.replace(text_body, text_body.replace(old_text, new_text, 1), 1)

    # 2. loc_10045761: if g_guiShader ([0x1046cefc], loaded in %6) is NULL,
    #    skip its uniform update and proceed to loc_100457D6.
    gui_body = definition(result, 'loc_10045761')
    old_gui = 'br i1 %72, label %l_1, label %l_2'
    new_gui = (
        '%ui_scale_gui_null = icmp eq i32 %6, 0\n'
        'br i1 %ui_scale_gui_null, label %l_gui_null, label %l_gui_present\n'
        'l_gui_null:\n'
        'musttail call fastcc void @loc_100457D6(%_cpu* %cpu) nounwind\n'
        'ret void\n'
        'l_gui_present:\n'
        'br i1 %72, label %l_1, label %l_2'
    )
    assert gui_body.count(old_gui) == 1
    result = result.replace(gui_body, gui_body.replace(old_gui, new_gui, 1), 1)
    return result
