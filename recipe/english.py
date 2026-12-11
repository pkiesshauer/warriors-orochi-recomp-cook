"""Translate the port's setup program (and two in-game window titles) from Portuguese to English.

Replaces whole C++ string literals, so settings keys and code stay untouched. Any text with a
Portuguese accent that is left over is reported, so a newer port version can't slip through unseen.
usage: english.py <port folder>"""
import re, subprocess, sys
from pathlib import Path

TEXT = {
    'setup_screen.cpp': {
        'Jogo': 'Game', 'Gráficos': 'Graphics', 'Áudio': 'Audio', 'Controles': 'Controls', 'Trapaças': 'Cheats',
        'Mover (analógico)': 'Move (stick)', 'Direcional': 'D-pad', 'Setas': 'Arrow keys',
        'X (pular, confirmar)': 'Cross (jump, confirm)', 'X, Espaço ou K': 'X, Space or K',
        'Quadrado (ataque normal)': 'Square (normal attack)', 'Z, J ou 0 do teclado numérico': 'Z, J or numpad 0',
        'Triângulo (ataque carregado)': 'Triangle (charge attack)', 'V, I ou 1 do teclado numérico': 'V, I or numpad 1',
        'Círculo (musou, voltar)': 'Circle (Musou, back)', 'C, L ou Esc': 'C, L or Esc',
        'Shift esquerdo / Shift direito ou U': 'Left Shift / Right Shift or U',
        'Enter / Tab ou Backspace': 'Enter / Tab or Backspace', 'Tela cheia': 'Full screen',
        'Screenshot (pasta data)': 'Screenshot (data folder)', 'Fechar o jogo': 'Close the game',
        'Direcional ↑': 'D-pad ↑', 'Direcional ↓': 'D-pad ↓', 'Direcional ←': 'D-pad ←', 'Direcional →': 'D-pad →',
        'Y / Triângulo': 'Y / Triangle', 'B / Círculo': 'B / Circle', 'A / Cruz': 'A / Cross', 'X / Quadrado': 'X / Square',
        'Analógico esq. (L3)': 'Left stick (L3)', 'Analógico dir. (R3)': 'Right stick (R3)', 'Nenhum': 'None',
        'Mover ↑ (analógico)': 'Move ↑ (stick)', 'Mover ↓ (analógico)': 'Move ↓ (stick)',
        'Mover ← (analógico)': 'Move ← (stick)', 'Mover → (analógico)': 'Move → (stick)',
        'Clique esquerdo': 'Left click', 'Clique direito': 'Right click', 'Botão do meio': 'Middle button',
        'Mouse lateral': 'Mouse side', 'Mouse avançar': 'Mouse forward', 'Mouse voltar': 'Mouse back',
        'Roda ↑': 'Wheel ↑', 'Roda ↓': 'Wheel ↓', 'Espaço': 'Space',
        'Seta ↑': 'Arrow ↑', 'Seta ↓': 'Arrow ↓', 'Seta ←': 'Arrow ←', 'Seta →': 'Arrow →',
        'Shift esq.': 'Left Shift', 'Shift dir.': 'Right Shift', 'Ctrl esq.': 'Left Ctrl', 'Ctrl dir.': 'Right Ctrl',
        'Alt esq.': 'Left Alt', 'Alt dir.': 'Right Alt', 'Tecla ': 'Key ',
        r' saiu de \"': r' was removed from \"',
        'F9, F10 e F12 são atalhos do port (captura, tela cheia, screenshot).':
            'F9, F10 and F12 are shortcuts of the port (capture, full screen, screenshot).',
        'adicionar: aperte…': 'add: press…', 'aperte…': 'press…', 'Mouse no jogo: ': 'Mouse in the game: ',
        'ligado': 'on', 'desligado': 'off',
        r'Aperte a tecla, o botão do mouse ou gire a roda para \"': r'Press the key or mouse button, or turn the wheel, for \"',
        r'\". Esc cancela.': r'\". Esc cancels.',
        'Enter: trocar (só a nova tecla). Insert: adicionar mais uma (até 4). Delete: padrão desta ação. ':
            'Enter: change (only the new key). Insert: add another (up to 4). Delete: default for this action. ',
        'R: restaura todas. M: liga/desliga o mouse. Atalhos fixos: F10 tela cheia, F12 screenshot, Alt+F4 fechar.':
            'R: restore all. M: mouse on/off. Fixed shortcuts: F10 full screen, F12 screenshot, Alt+F4 close.',
        'Controles — botões do jogador 1': 'Controls — player 1 buttons',
        'Controles — botões do jogador 2': 'Controls — player 2 buttons',
        'Controles — teclado e mouse': 'Controls — keyboard and mouse',
        r'Aperte no controle o botão que vai fazer \"': r'Press the controller button that should do \"',
        'Enter (ou A / clique): trocar o botão escolhido. Se o novo botão já fizer outra ação, ':
            'Enter (or A / click): change the selected button. If the new button already does something else, ',
        'as duas trocam de lugar. Delete: volta este ao padrão. R: restaura todos. Em dourado: ':
            'the two swap places. Delete: back to default. R: restore all. In gold: ',
        'botões diferentes do padrão.': 'buttons that differ from the default.', 'Voltar': 'Back',
        '↑↓←→ escolher    Enter trocar    Insert adicionar    Delete padrão    R restaurar    M mouse    Esc voltar':
            '↑↓←→ select    Enter change    Insert add    Delete default    R restore    M mouse    Esc back',
        '↑↓←→ escolher    Enter trocar    Delete padrão    R restaurar todos    Esc voltar':
            '↑↓←→ select    Enter change    Delete default    R restore all    Esc back',
        'jogador ': 'player ', 'sem jogador': 'no player',
        'Nenhum controle conectado (o teclado continua funcionando).': 'No controller connected (the keyboard still works).',
        'Jogo (ISO)': 'Game (ISO)', 'Selecionar outra ISO': 'Choose another ISO', 'Save automático': 'Automatic save',
        'Renderizador': 'Renderer', 'Resolução interna': 'Internal resolution', 'Proporção da tela': 'Aspect ratio',
        'Modo de exibição': 'Display mode', 'Tamanho da janela': 'Window size', 'Desentrelaçamento': 'Deinterlacing',
        'Suavização (FXAA)': 'Smoothing (FXAA)', 'Correção de linhas': 'Line fix', 'Soldados desenhados': 'Soldiers drawn',
        'Som do jogo': 'Game sound', 'Invencível': 'Invincible', 'Vida infinita': 'Infinite health',
        'Musou infinito': 'Infinite Musou', 'Pontos infinitos': 'Infinite points',
        'Controle do jogador 1': 'Player 1 controller', 'Controle do jogador 2': 'Player 2 controller',
        'Teclado controla': 'Keyboard controls', 'Botões do jogador 1': 'Player 1 buttons', 'Botões do jogador 2': 'Player 2 buttons',
        'Teclado e mouse': 'Keyboard and mouse', 'nenhum conectado': 'none connected', 'Automático: ': 'Automatic: ',
        ' (desconectado)': ' (disconnected)', 'Nenhuma ISO selecionada': 'No ISO selected',
        'Procurar no computador…': 'Browse…', 'Ligado': 'On', 'Desligado': 'Off',
        'Próprio do port (PCSX2 não compilado)': 'Built-in (PCSX2 not compiled)', 'PCSX2 (recomendado)': 'PCSX2 (recommended)',
        'Próprio do port': 'Built-in', '640x448 (só no PCSX2)': '640x448 (PCSX2 only)', ' (nativa)': ' (native)',
        '4:3 (só no PCSX2)': '4:3 (PCSX2 only)', 'Tela cheia (sem bordas)': 'Full screen (borderless)', 'Janela': 'Window',
        'Automático (mistura os campos)': 'Automatic (blends fields)',
        'Nítido, sem tremor (recomendado)': 'Sharp, no shaking (recommended)', 'Ligada': 'On', 'Desligada': 'Off',
        'Ligada (recomendado)': 'On (recommended)', 'Original (até 51)': 'Original (up to 51)',
        'Máximo (até 147)': 'Maximum (up to 147)', 'Mais (até 100)': 'More (up to 100)',
        'Jogador 1': 'Player 1', 'Jogador 2': 'Player 2', 'Ninguém (desligado)': 'Nobody (off)', 'Padrão': 'Default',
        ' trocado': ' changed', ' — Enter para configurar': ' — Enter to set up', ' trocada': ' changed',
        ' · mouse ligado': ' · mouse on', ' · mouse desligado': ' · mouse off',
        'Qual ISO o jogo abre. Aqui aparecem as ISOs compatíveis da mesma pasta, como a ':
            'Which ISO the game opens. Compatible ISOs from the same folder appear here, such as the ',
        'tradução em português. Os saves são os mesmos para todas.': 'Portuguese translation. They all share the same saves.',
        'Escolha a ISO do Warriors Orochi (USA, SLUS-21662) em qualquer pasta ou disco. ':
            'Choose the Warriors Orochi ISO (USA, SLUS-21662) in any folder or drive. ',
        'O nome do arquivo não importa: o Setup confere se o jogo é compatível.':
            "The file name doesn't matter: the setup checks that the game is compatible.",
        'Ao fim de cada batalha o jogo salva sozinho, sem perguntar. O save anterior fica ':
            'The game saves by itself after each battle, without asking. The previous save is ',
        'guardado na pasta mc0-backup. Durante a batalha, salve pelo menu de pausa.':
            'kept in the mc0-backup folder. During a battle, save from the pause menu.',
        'Este programa foi compilado sem o renderizador do PCSX2, por isso só o próprio do port ':
            'This program was built without the PCSX2 renderer, so only the built-in one ',
        'está disponível. Para ter o PCSX2 (resolução maior e 16:9), compile de novo com ':
            'is available. For PCSX2 (higher resolution and 16:9), build again with ',
        'PCSX2: o GS do PCSX2 em Direct3D 11, com resolução maior e 16:9. ':
            "PCSX2: PCSX2's graphics in Direct3D 11, with higher resolution and 16:9. ",
        'Próprio: o renderizador original do port, em 640x448.': "Built-in: the port's original renderer, at 640x448.",
        'Resolução em que o PCSX2 desenha o jogo. Mais alta deixa a imagem mais ':
            'Resolution at which the game is drawn. Higher makes the picture ',
        'nítida e exige mais da placa de vídeo.': 'sharper and needs a faster graphics card.',
        '16:9 usa o patch widescreen do jogo (visão mais larga). ': '16:9 uses the widescreen patch (wider view). ',
        'Menus 2D e vídeos ficam esticados.': '2D menus and films are stretched.',
        'Tela cheia sem bordas cobre o monitor inteiro sem trocar a resolução do Windows. ':
            "Borderless full screen covers the whole monitor without changing Windows' resolution. ",
        'Durante o jogo, F10 alterna entre tela cheia e janela.': 'In the game, F10 switches between full screen and window.',
        'Tamanho inicial da janela. Ela pode ser redimensionada ou maximizada durante o jogo.':
            'Initial window size. You can resize or maximize it while playing.',
        'Nítido mostra cada campo na altura certa: imagem e texto nítidos e menus parados, sem ':
            'Sharp shows each field at the right height: crisp picture and text, and steady menus without ',
        'tremer. Automático mistura os campos como o PCSX2 faz, com leve borrão.':
            'shaking. Automatic blends the fields as PCSX2 does, with a slight blur.',
        'Suaviza o serrilhado das bordas com um filtro leve de pós-processamento.':
            'Smooths jagged edges with a light post-processing filter.',
        'Remove linhas finas que aparecem em resolução acima da nativa: bordas de ':
            'Removes thin lines that appear above native resolution: edges of ',
        'sprites do HUD e emendas nos efeitos de tela cheia. Sem efeito em 1x.':
            'on-screen displays and seams in full-screen effects. No effect at 1x.',
        'Quantos soldados e oficiais o jogo desenha de corpo inteiro. No original, os mais ':
            'How many soldiers and officers are drawn in full. In the original, the more ',
        'distantes aparecem só com a barra de vida. Mais soldados pesam um pouco no desempenho.':
            'distant ones show only their health bar. More soldiers cost a little speed.',
        'Som do jogo pela emulação do SPU2 (sem reverb ainda). Desligado, o jogo fica mudo.':
            'Game sound through SPU2 emulation (no reverb yet). Off makes the game silent.',
        'Volume geral do jogo e dos vídeos, de 0 a 100%.': 'Overall volume of the game and films, from 0 to 100%.',
        'Os golpes não tiram vida do seu personagem (jogadores 1 e 2). Ele ainda é ':
            "Hits don't take health from your character (players 1 and 2). They can still be ",
        'derrubado e empurrado normalmente.': 'knocked down and pushed as usual.',
        'A barra de vida volta a ficar cheia a todo momento durante a batalha.':
            'The health bar refills constantly during battle.',
        'A barra de musou fica sempre cheia: o ataque musou dura enquanto o botão ':
            'The Musou bar is always full: the Musou attack lasts as long as you ',
        'estiver apertado.': 'hold the button.',
        'Pontos de crescimento sempre em 99999 no acampamento. O save guarda o ':
            'Growth points always at 99999 in the camp. The save keeps whatever ',
        'valor que estiver lá ao salvar.': 'value is there when you save.',
        'Qual controle é deste jogador. Automático: o 1º controle livre vai para o jogador 1 e o ':
            "Which controller is this player's. Automatic: the first free controller goes to player 1 and the ",
        'seguinte para o jogador 2. Aperte um botão no controle para ver na lista abaixo qual é ele.':
            'next to player 2. Press a button on a controller to see which one it is in the list below.',
        'Qual jogador o teclado controla, junto com o controle desse jogador. Útil para jogar a ':
            "Which player the keyboard controls, together with that player's controller. Useful for ",
        'dois com um só controle.': 'two players with one controller.',
        'Troca qual botão do controle faz cada ação do PS2 (por exemplo, pular no B em vez do A). ':
            'Changes which controller button does each PS2 action (for example, jump with B instead of A). ',
        'Cada jogador tem o seu próprio mapa.': 'Each player has their own layout.',
        'Troca as teclas do teclado e os botões do mouse de cada ação (até 4 por ação), e liga ou ':
            'Changes the keys and mouse buttons for each action (up to 4 each), and turns ',
        'desliga o mouse no jogo. Padrão: clique esquerdo ataca, direito faz o ataque carregado.':
            'the mouse on or off. Default: left click attacks, right click does the charge attack.',
        'Salva as opções e abre o jogo.': 'Saves the options and starts the game.',
        'Salva as opções e fecha. Depois é só abrir WarriorsOrochi.exe.':
            'Saves the options and closes. Then just open WarriorsOrochi.exe.',
        'Fecha sem salvar as mudanças.': 'Closes without saving the changes.',
        'Esta ISO não é compatível: o port só abre o Warriors Orochi (USA) e versões ':
            "This ISO isn't compatible: the port only opens Warriors Orochi (USA) and versions ",
        'dele que mudam apenas textos, como a tradução.': 'of it that change only text, such as the translation.',
        'Setup do port para PC': 'PC port setup', 'Salvar e jogar': 'Save and play', 'Salvar': 'Save', 'Sair': 'Exit',
        'Controles de jogo conectados ao Windows também funcionam. Com a janela ':
            'Game controllers connected to Windows work too. While the game ',
        'do jogo fora de foco, o controle é ignorado.': "window isn't in front, the controller is ignored.",
        'Q/E ou Tab trocar de aba    ↑↓ escolher    ←→ alterar    Enter confirmar    Esc sair':
            'Q/E or Tab switch tab    ↑↓ select    ←→ change    Enter confirm    Esc exit',
    },
    'setup_win32.cpp': {
        r'Imagem de disco (*.iso)\0*.iso\0Todos os arquivos (*.*)\0*.*\0': r'Disc image (*.iso)\0*.iso\0All files (*.*)\0*.*\0',
        'Selecione a ISO do Warriors Orochi': 'Choose the Warriors Orochi ISO',
    },
    'pcsx2_window.cpp': {
        'Warriors Orochi | captura salva em logs': 'Warriors Orochi | capture saved in logs',
        'Warriors Orochi | screenshot salvo na pasta data': 'Warriors Orochi | screenshot saved in the data folder',
    },
}

LITERAL = re.compile(r'"((?:[^"\\]|\\.)*)"')


def main():
    root = Path(sys.argv[1])
    left, unused = [], []
    for name, table in TEXT.items():
        path = f'src/{name}'
        text = subprocess.run(['git', '-C', str(root), 'show', f'HEAD:{path}'], check=True, capture_output=True).stdout.decode('utf8')
        used = set()

        def swap(match):
            if match.group(1) in table:
                used.add(match.group(1))
                return f'"{table[match.group(1)]}"'
            return match.group(0)

        lines = text.split('\n')
        for i, line in enumerate(lines):
            if line.strip().startswith(('//', '#')):
                continue
            lines[i] = LITERAL.sub(swap, line)
            left += [f'{name}:{i + 1}: {s}' for s in LITERAL.findall(lines[i].split(' // ')[0]) if re.search('[À-ÖØ-öø-ÿ]', s)]
        unused += [f'{name}: {s}' for s in table if s not in used]
        (root / path).write_bytes('\n'.join(lines).encode('utf8'))
    for item in left:
        print(f'not translated: {item}')
    for item in unused:
        print(f'no longer in the port: {item}')
    print(f'{sum(map(len, TEXT.values())) - len(unused)} texts translated, {len(left)} left in Portuguese')


if __name__ == '__main__':
    main()
