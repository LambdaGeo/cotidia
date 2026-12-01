
## Leitura pela câmera (2026-12-01)

No celular, o botão "📷 Ler código de barras (ISBN)" abre a câmera traseira e lê o EAN-13 do livro (prefixo 978/979, que é o próprio ISBN-13). Em seguida, envia o formulário, e a busca por ISBN acima faz o resto.

A leitura usa o leitor nativo do navegador (`BarcodeDetector`, presente no Chrome para Android), sem biblioteca extra. Onde ele não existe (Safari, navegadores de computador), o botão simplesmente não aparece. A câmera exige HTTPS, que é o caso pelo Tailscale.

Se o ISBN não for encontrado, o formulário volta já preenchido com ele, e só falta digitar o título.
