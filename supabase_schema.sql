-- ==========================================
-- 1. CONFIGURAÇÕES GERAIS E MODOS
-- ==========================================
create table server_configs (
  server_id bigint primary key,
  
  -- Modos de Operação
  server_mode text default 'GUILD', -- 'GUILD' (Ticket System) ou 'ALLIANCE' (Fast Invite)
  albion_alliance_id text,
  
  -- Configurações Regionais
  language text default 'pt-br',
  albion_region text default 'Americas',
  timezone_offset int default 0,
  
  -- Flags
  auto_nickname boolean default true,
  remove_other_roles boolean default true,
  
  -- IDs de Cargos
  admin_role_id bigint, 
  support_role_id bigint, -- Moderadores que veem os tickets
  guest_role_id bigint, 
  member_role_id bigint,
  alliance_member_role_id bigint,
  
  -- IDs de Canais/Categorias Estruturais
  category_tickets bigint, -- Categoria onde os tickets de aplicação serão abertos
  channel_welcome bigint,
  channel_commands bigint,
  channel_logs bigint, -- Histórico de aprovações/rejeições
  
  created_at timestamp with time zone default timezone('utc'::text, now())
);

-- ==========================================
-- 2. GESTÃO DE APLICAÇÕES (Sistema de Tickets)
-- ==========================================
create table applications (
  id uuid default uuid_generate_v4() primary key,
  server_id bigint references server_configs(server_id) on delete cascade,
  discord_user_id bigint not null,
  albion_ign text not null,
  
  -- Dados do Ticket
  ticket_channel_id bigint, -- ID do canal privado criado para conversa
  
  -- Snapshots de Stats
  total_fame bigint,
  pve_fame bigint,
  pvp_fame bigint,
  guild_name_at_time text,
  
  status text default 'OPEN', -- 'OPEN' (Ticket aberto), 'APPROVED', 'REJECTED'
  
  created_at timestamp with time zone default now(),
  updated_at timestamp with time zone default now()
);

-- ==========================================
-- 3. GESTÃO DE GUILDAS (Tracked Guilds)
-- ==========================================
create table tracked_guilds (
  id uuid default uuid_generate_v4() primary key,
  server_id bigint references server_configs(server_id) on delete cascade,
  albion_guild_id text not null,
  albion_guild_name text not null,
  guild_tag text,
  discord_role_id bigint,
  min_pve_fame bigint default 0,
  min_pvp_fame bigint default 0,
  unique(server_id, albion_guild_id)
);

-- ==========================================
-- 4. MEMBROS E BLACKLIST
-- ==========================================
create table registered_members (
  discord_user_id bigint primary key,
  albion_ign text unique not null,
  albion_guild_id text,
  albion_alliance_id text,
  registered_at timestamp with time zone default now(),
  last_updated_at timestamp with time zone default now()
);

create table blacklist (
  id uuid default uuid_generate_v4() primary key,
  server_id bigint references server_configs(server_id) on delete cascade,
  albion_ign text not null,
  reason text,
  banned_by_discord_id bigint,
  created_at timestamp with time zone default now(),
  unique(server_id, albion_ign)
);

-- ==========================================
-- 5. PERMISSÕES
-- ==========================================
create table command_permissions (
  id uuid default uuid_generate_v4() primary key,
  server_id bigint references server_configs(server_id) on delete cascade,
  command_name text not null,
  allowed_role_id bigint not null,
  unique(server_id, command_name, allowed_role_id)
);