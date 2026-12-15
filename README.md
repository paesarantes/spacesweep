# 🧹 Limpador de PC

Script em Python, em **um único arquivo** e sem dependências externas, que encontra o que está ocupando espaço à toa no seu computador e apaga **somente depois da sua confirmação**.

Funciona em **Windows** (foco principal), **Linux** e **macOS**.

---

## ✨ O que ele faz

O script trabalha em 4 fases independentes. Você escolhe quais rodar.

| Fase | O que procura | Nível de segurança |
|------|---------------|--------------------|
| **1. Lixo seguro** | Temporários, caches de navegadores, lixeira, relatórios de erro, miniaturas, cache do Windows Update, cache do pip/npm | ✅ Seguro, tudo é recriado automaticamente |
| **2. Arquivos grandes** | Arquivos acima de 300 MB nas suas pastas pessoais | ⚠️ Revisão manual |
| **3. Instaladores antigos** | `.exe`, `.msi`, `.iso`, `.zip`, `.rar`, `.7z` e similares em Downloads com mais de 60 dias | ⚠️ Revisão manual |
| **4. Duplicados** | Cópias idênticas (comparadas pelo conteúdo) de arquivos acima de 5 MB | ⚠️ Revisão manual |

### Detalhes da Fase 1 (Windows)

- Temporários do usuário (`%TEMP%`) e do Windows (`C:\Windows\Temp`)
- Prefetch
- Cache do Windows Update (`SoftwareDistribution\Download`)
- Crash dumps e relatórios de erro (WER, Minidump)
- Miniaturas do Explorer (`thumbcache_*.db`)
- Cache do **Chrome**, **Edge** e **Firefox** (senhas, cookies e histórico **não** são tocados)
- Cache do pip e do npm
- Lixeira

> No Linux e no macOS ele limpa `~/.cache`, `/tmp`, logs do usuário, miniaturas, cache do pip/npm e a lixeira.

---

## 📋 Requisitos

- **Python 3.7+**
- Nenhuma biblioteca externa, só a biblioteca padrão

---

## 🚀 Como usar

1. Baixe o arquivo `limpador_pc.py`.
2. Abra o terminal na pasta onde ele está.
3. Execute:

   ```bash
   python limpador_pc.py
   ```

   No Linux/macOS, use `python3 limpador_pc.py`.

4. No menu, escolha as fases e depois os itens que quer apagar.

### Rodando como Administrador (Windows)

Para limpar também as pastas do sistema (`Windows\Temp`, Prefetch, Windows Update), abra o **Prompt de Comando** ou o **PowerShell** como Administrador e rode o script por lá. Sem isso, essas categorias são puladas ou limpas só parcialmente.

---

## 🖥️ Exemplo de uso

```text
============================================================
            LIMPADOR DE PC — espaço em disco
============================================================
Disco C:\: 450.12 GB usados de 476.00 GB  |  livre: 25.88 GB

Fases disponíveis:
  [1] Lixo seguro (temporários, caches, lixeira)
  [2] Arquivos grandes
  [3] Instaladores antigos em Downloads
  [4] Arquivos duplicados
  [T] Todas
  [0] Sair

Quais executar? (ex: 1,2 | T = todas | 0 = sair): 1

=== 1) LIXO SEGURO (temporários, caches, lixeira...) ===

  [ 1]    4.21 GB  Cache do Chrome  —  Cache do Google Chrome
  [ 2]    2.87 GB  Temporários do usuário  —  Arquivos temporários dos programas
  [ 3]    1.10 GB  Lixeira  —  Arquivos já deletados que ainda ocupam espaço

  Total recuperável: 8.18 GB

Quais limpar? (ex: 1,3,5-7 | 'todos' | Enter para pular): todos
Confirma a exclusão? [s/N]: s
```

Os valores acima são só ilustrativos.

---

## 🎛️ Como escolher itens

Sempre que o script pedir uma seleção, você pode usar:

| Digite | Efeito |
|--------|--------|
| `3` | Só o item 3 |
| `1,4,6` | Itens 1, 4 e 6 |
| `2-5` | Do 2 ao 5 |
| `todos` | Todos os itens da lista |
| *Enter* | Pular a etapa |

---

## 🛡️ Segurança

- **Nada é apagado sem confirmação.** Sempre aparece um resumo e um `[s/N]` antes.
- A confirmação repete a pergunta até a resposta ser válida, e **Enter significa "não"**.
- Nas fases 2, 3 e 4, a exclusão é **permanente** (não vai para a lixeira). Confira a lista com atenção.
- Na fase de duplicados, o script **mantém sempre o arquivo mais antigo** de cada grupo e só lista as cópias extras.
- Arquivos em uso pelo sistema são **pulados** sem causar erro.
- Pastas de sistema como `Windows`, `Program Files`, `AppData` e `node_modules` são ignoradas na busca por arquivos grandes e duplicados.
- Links simbólicos não são seguidos.

> ⚠️ **Recomendação:** antes da primeira execução, faça backup do que for importante. Use por sua conta e risco.

---

## ⚙️ Personalização

Alguns valores podem ser ajustados direto no código:

| O que mudar | Onde | Padrão |
|-------------|------|--------|
| Tamanho mínimo de "arquivo grande" | `fase_arquivos_grandes(limite_mb=300)` | 300 MB |
| Idade mínima dos instaladores | `fase_instaladores(dias=60)` | 60 dias |
| Extensões consideradas instaladores | variável `exts` em `fase_instaladores` | `.exe .msi .iso .zip ...` |
| Tamanho mínimo para duplicados | filtro em `fase_duplicados` | 5 MB |
| Pastas varridas | função `pastas_usuario()` | Downloads, Documentos, Desktop, Imagens, Vídeos, Músicas |
| Pastas ignoradas | conjunto `PASTAS_IGNORADAS` | veja o código |
| Novas categorias de lixo | função `categorias_lixo()` | adicione uma tupla `(nome, descrição, [padrões])` |

---

## 🧠 Como funciona por dentro

- **Menu em loop:** um `while` mantém o menu ativo até você escolher sair, permitindo várias rodadas de limpeza.
- **Duplicados:** primeiro agrupa por tamanho, depois calcula o hash MD5 só dos candidatos, o que é bem mais rápido que comparar tudo.
- **Lixeira no Windows:** usa as APIs do shell (`SHQueryRecycleBinW` e `SHEmptyRecycleBinW`) via `ctypes`.
- **Padrões de caminho:** usa `glob` e variáveis de ambiente (`%LOCALAPPDATA%`, `%TEMP%`...) para achar os perfis dos navegadores.

---

## ❓ Problemas comuns

**Algumas categorias aparecem com 0 B ou não aparecem.**
Provavelmente precisam de permissão de administrador, ou o programa correspondente não está instalado.

**Liberou menos espaço do que o previsto.**
Arquivos em uso no momento são pulados. Feche navegadores e programas e rode de novo.

**A fase de duplicados está demorando.**
Ela lê o conteúdo dos arquivos para compará-los. Em pastas com muitos arquivos grandes, é normal levar alguns minutos.

**O Windows pede para "abrir com..." ao dar dois cliques.**
Rode pelo terminal com `python limpador_pc.py`, ou clique com o botão direito e escolha "Abrir com Python".

---

## 📄 Licença

Uso livre. Modifique e distribua como quiser, sem garantias de qualquer tipo.
