import { Link } from "@tanstack/react-router"
import type * as React from "react"

import APP_URLS from "../APP_URLS"
import { type ClientType } from "../types/models"

import ConditionalWrapper from "./ConditionalWrapper"

type InputClient = ClientType | Pick<ClientType, "firstname" | "surname">

type PlainClientNameProps = {
    /** Klient nebo alespoň objekt s křestním jménem a příjmením. */
    client: InputClient
    /** Zobraz jméno klienta tučně (true). */
    bold: boolean
}

const PlainClientName: React.FC<PlainClientNameProps> = ({ client, bold }) => (
    <span data-qa="client_name" data-gdpr>
        <strong>{client.surname}</strong>{" "}
        <ConditionalWrapper
            condition={bold}
            wrapper={(children): React.ReactNode => <strong>{children}</strong>}>
            {client.firstname}
        </ConditionalWrapper>
    </span>
)

type ClientNameProps = {
    /** Klient nebo alespoň objekt s křestním jménem a příjmením. */
    client: InputClient
    /** Vytvoř odkaz na kartu klienta (true). */
    link?: boolean
    /** Zobraz jméno klienta tučně (true). */
    bold?: boolean
    /** Dodatečná CSS třída. */
    className?: string
}

/** Komponenta pro jednotné zobrazení jména klienta napříč aplikací. */
const ClientName: React.FC<ClientNameProps> = ({
    client,
    link = false,
    bold = false,
    className,
}) => {
    // element, ne komponenta definovana v renderu — ta by mela pri kazdem renderu novy typ,
    // takze by React podstrom odmountoval a znovu namountoval
    const plainName = <PlainClientName client={client} bold={bold} />
    return (
        <span className={className}>
            {"id" in client && link ? (
                <Link to={`${APP_URLS.klienti.url}/${client.id}`}>{plainName}</Link>
            ) : (
                plainName
            )}
        </span>
    )
}

export default ClientName
