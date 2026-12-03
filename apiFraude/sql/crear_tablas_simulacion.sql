USE [Fraude_Mart];
GO

IF OBJECT_ID('dbo.SimTransaccion', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.SimTransaccion (
        transaction_simulada_id BIGINT IDENTITY(1,1) PRIMARY KEY,
        customer_id INT NOT NULL,
        card_id VARCHAR(50) NOT NULL,
        pos_id VARCHAR(50) NOT NULL,
        amount_usd DECIMAL(18,2) NOT NULL,
        risk_score DECIMAL(9,6) NOT NULL,
        decision VARCHAR(30) NOT NULL,
        fecha_hora DATETIME2 NOT NULL,
        message_status VARCHAR(30) NOT NULL,
        description VARCHAR(500) NOT NULL
    );
END;
GO

IF OBJECT_ID('dbo.SimAlerta', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.SimAlerta (
        alerta_id BIGINT IDENTITY(1,1) PRIMARY KEY,
        transaction_simulada_id BIGINT NOT NULL,
        customer_id INT NOT NULL,
        card_id VARCHAR(50) NOT NULL,
        decision VARCHAR(30) NOT NULL,
        risk_score DECIMAL(9,6) NOT NULL,
        estado VARCHAR(30) NOT NULL,
        fecha_hora DATETIME2 NOT NULL,
        description VARCHAR(500) NOT NULL,
        CONSTRAINT FK_SimAlerta_SimTransaccion
            FOREIGN KEY (transaction_simulada_id)
            REFERENCES dbo.SimTransaccion(transaction_simulada_id)
    );
END;
GO

IF OBJECT_ID('dbo.SimBloqueoTarjeta', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.SimBloqueoTarjeta (
        card_id VARCHAR(50) PRIMARY KEY,
        customer_id INT NOT NULL,
        bloqueada BIT NOT NULL DEFAULT 0,
        fecha_bloqueo DATETIME2 NULL,
        reason VARCHAR(500) NULL
    );
END;
GO

IF OBJECT_ID('dbo.SimMensaje', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.SimMensaje (
        mensaje_id BIGINT IDENTITY(1,1) PRIMARY KEY,
        transaction_simulada_id BIGINT NOT NULL,
        status VARCHAR(30) NOT NULL,
        message VARCHAR(500) NOT NULL,
        fecha_hora DATETIME2 NOT NULL,
        CONSTRAINT FK_SimMensaje_SimTransaccion
            FOREIGN KEY (transaction_simulada_id)
            REFERENCES dbo.SimTransaccion(transaction_simulada_id)
    );
END;
GO
