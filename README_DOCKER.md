# Execução via Docker - Sistema Folha e Prestação de Contas (INOVAS PE)

## Pré-requisitos
- Docker e Docker Compose instalados.

## Como iniciar o sistema

1. Extraia o arquivo ZIP e abra o terminal na pasta `inovas_folha_sistema`.
2. Execute o comando:

```bash
docker compose up -d --build
```

3. Acesse no navegador:
   - **http://localhost:5050**

## Persistência de Dados e Exportações
- **Banco de dados SQLite (`inovas_folha.db`)**: Armazenado no volume Docker `inovas_db_data` (`/app/data/inovas_folha.db`), garantindo que seus cadastros e lançamentos não sejam perdidos ao reiniciar ou atualizar o container. Na primeira execução, o banco pré-existente é copiado automaticamente para o volume.
- **Relatórios gerados (Excel e Word)**: Salvos localmente na pasta `./exports` mapeada para `/app/exports`.

## Comandos Úteis
- **Ver logs em tempo real:** `docker compose logs -f`
- **Parar o sistema:** `docker compose down`
- **Backup manual do banco de dados:**
  ```bash
  docker cp inovas_folha_sistema:/app/data/inovas_folha.db ./backup_inovas_folha.db
  ```
