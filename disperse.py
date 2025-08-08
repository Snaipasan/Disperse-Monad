import asyncio
from web3 import Web3
from concurrent.futures import ThreadPoolExecutor

# Configurações
RPC_URL = "https://testnet-rpc.monad.xyz"  # RPC para rede Monad Testnet
GAS_LIMIT = 21000  # Gas padrão para transações simples

def send_transaction(web3, from_account, to_address, private_key):
    try:
        nonce = web3.eth.get_transaction_count(from_account.address)
        gas_price = web3.eth.gas_price  # Obter gasPrice da rede
        gas_cost = GAS_LIMIT * gas_price
        balance = web3.eth.get_balance(from_account.address)

        # Certifique-se de que há saldo suficiente para cobrir o gás e o envio
        if balance <= gas_cost:
            print(f"Saldo insuficiente para pagar a taxa de gas: {from_account.address}")
            return

        adjusted_amount = balance - gas_cost  # Enviar todo o saldo menos o gás
        if adjusted_amount <= 0:
            print(f"Saldo insuficiente na carteira {from_account.address}")
            return

        tx = {
            'to': to_address,
            'value': adjusted_amount,
            'gas': GAS_LIMIT,
            'gasPrice': gas_price,
            'nonce': nonce,
            'chainId': web3.eth.chain_id
        }

        signed_tx = web3.eth.account.sign_transaction(tx, private_key)

        # Enviar a transação diretamente
        tx_hash = web3.eth.send_raw_transaction(signed_tx.rawTransaction)  # Verifique se rawTransaction é acessado corretamente
        print(f"Transação enviada: {web3.to_hex(tx_hash)}")

    except Exception as e:
        print(f"Erro ao enviar transação: {e}")

def read_private_keys(file_path):
    with open(file_path, 'r') as file:
        return [line.strip() for line in file if line.strip()]

def check_balances(web3, private_keys):
    for pk in private_keys:
        account = web3.eth.account.from_key(pk)
        balance = web3.eth.get_balance(account.address)
        print(f"Saldo da carteira {account.address}: {web3.from_wei(balance, 'ether')} MON")

def menu():
    print("Escolha uma opção:")
    print("1. Um para vários")
    print("2. Vários para um")
    print("3. Verificar saldos")
    return input("Digite o número da opção: ").strip()

def main():
    web3 = Web3(Web3.HTTPProvider(RPC_URL))
    if not web3.is_connected():
        raise Exception("Erro ao conectar na Monad testnet")

    private_keys = read_private_keys('wallet.txt')
    choice = menu()

    if choice == "1":
        sender_pk = input("Digite a chave privada da wallet que enviará os fundos: ").strip()
        if len(sender_pk) != 64:
            print("Chave privada inválida.")
            return

        sender_account = web3.eth.account.from_key(sender_pk)
        destinations = [dest.strip() for dest in input("Digite os endereços de destino separados por vírgula: ").split(',')]
        amount = int(input("Digite o valor a ser enviado para cada destino (em wei): "))

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        with ThreadPoolExecutor() as pool:
            tasks = [
                loop.run_in_executor(pool, send_transaction, web3, sender_account, dest, sender_pk)
                for dest in destinations
            ]
            loop.run_until_complete(asyncio.gather(*tasks))

    elif choice == "2":
        destination = input("Digite o endereço da wallet que receberá os fundos: ").strip()
        if not web3.is_address(destination):
            print("Endereço de destino inválido.")
            return

        destination = web3.to_checksum_address(destination)
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        with ThreadPoolExecutor() as pool:
            tasks = [
                loop.run_in_executor(
                    pool,
                    send_transaction,
                    web3,
                    web3.eth.account.from_key(pk),
                    destination,
                    pk
                )
                for pk in private_keys
            ]
            loop.run_until_complete(asyncio.gather(*tasks))

    elif choice == "3":
        check_balances(web3, private_keys)
    else:
        print("Opção inválida.")

if __name__ == "__main__":
    main()
