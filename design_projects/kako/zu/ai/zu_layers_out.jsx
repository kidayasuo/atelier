// zu_layers_out.jsx — ../out の SVG を全部、選ぶ窓なしで .ai にする（zu_layers.jsx を使う）
#target illustrator
var ZU_FILES = Folder(File($.fileName).parent.parent.fsName + '/out').getFiles('*.svg');
$.evalFile(File(File($.fileName).parent.fsName + '/zu_layers.jsx'));
